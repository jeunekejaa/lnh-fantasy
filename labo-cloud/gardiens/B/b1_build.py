"""gardiens_B etape 1 : tableau gardien x match (GSAx maison xG V4 et GSAx MoneyPuck).
Entrees : lab/xg_v4/xg_final.parquet (xg_cal = xG V4 hors echantillon : chaque tir predit par un modele entraine sur des matchs
anterieurs -- saisons passees + 1re moitie de la saison pour la 2e moitie ; niveau recale sur les matchs deja joues seulement),
lab/mpg_games.pkl (MoneyPuck par match), lab/gl.pkl.
Tirs : non bloques, filet non desert (en == 0), gardien connu.
Variantes par match : all, 5c5 (5 contre 5), sp (tout le reste : AN, IN, 4c4, 3c3), hd (xg_cal >= 0,15), reb (rebonds accordes).
Rebonds : un tir reb == 1 dont le tir precedent (meme match, meme equipe) est un arret -> l'arret a « donne » un rebond.
  Attendu par arret = taux de la ligue par (type, distance par 10 pi) sur les 3 saisons PRECEDENTES, recale par le ratio reel/attendu
  de la ligue sur les matchs deja joues de la saison (K = 2000 rebonds) ; valeur d'un rebond = xG moyen d'un tir de rebond des saisons precedentes.
  GSAx_reb = (rebonds attendus - rebonds accordes) x valeur.
Sortie : lab/gardiens_B/gg.pkl"""
import numpy as np, pandas as pd
L = '/home/claude/lab/'
d = pd.read_parquet(L + 'xg_v4/xg_final.parquet', columns=['game', 'season', 'per', 't', 'team', 'goalie', 'goal', 'ev', 'en', 'sk_for', 'sk_ag', 'xg_cal', 'reb', 'type', 'dist'])
d = d.sort_values(['game', 'per', 't'], kind='stable').reset_index(drop=True)
# originateur des rebonds (avant filtrage)
pg, pt, pe = d.game.shift(1), d.team.shift(1), d.ev.shift(1)
orig = (d.reb == 1) & (pg == d.game) & (pt == d.team) & (pe == 'shot-on-goal')
d['made_reb'] = 0; d.loc[orig.shift(-1, fill_value=False).values, 'made_reb'] = 1
d = d[(d.en == 0) & (d.goalie > 0)].copy()
d['s5'] = (d.sk_for == 5) & (d.sk_ag == 5); d['hd'] = d.xg_cal >= .15; d['save'] = d.ev == 'shot-on-goal'
d['dbin'] = (d.dist // 10).clip(upper=7).astype(int); d['typ'] = d.type.astype(str)
# rebonds attendus (strict : saisons precedentes)
d['p_reb'] = np.nan; val = {}
for s in sorted(d.season.unique()):
    past = d[(d.season < s) & (d.season >= s - 3) & d.save]
    if len(past) < 20000: continue
    tab = past.groupby(['typ', 'dbin']).made_reb.mean(); glob = past.made_reb.mean()
    m = (d.season == s) & d.save
    d.loc[m, 'p_reb'] = pd.Series(list(zip(d.loc[m, 'typ'], d.loc[m, 'dbin']))).map(tab).fillna(glob).values
    pr = d[(d.season < s) & (d.season >= s - 3) & (d.reb == 1)]; val[s] = pr.xg_cal.mean()
d['p_reb'] = d.p_reb.where(d.save, 0)
d['a_reb'] = (d.made_reb * d.save).astype(float)
gm = d.groupby(['season', 'game']).agg(a=('a_reb', 'sum'), e=('p_reb', 'sum')).reset_index().sort_values('game')
c = gm.groupby('season')[['a', 'e']].cumsum() - gm[['a', 'e']]; gm['rr'] = (c.a + 2000) / (c.e.fillna(0) + 2000)
d = d.merge(gm[['game', 'rr']], on='game'); d['e_reb'] = d.p_reb * d.rr
agg = {}
for nm, msk in (('all', None), ('5c5', 's5'), ('sp', '~s5'), ('hd', 'hd')):
    x = d if msk is None else (d[~d.s5] if msk == '~s5' else d[d[msk]])
    a = x.groupby(['goalie', 'season', 'game']).agg(u=('goal', 'size'), x=('xg_cal', 'sum'), g=('goal', 'sum'))
    agg[nm] = a.rename(columns=lambda c_: f'{c_}_{nm}')
r = d.groupby(['goalie', 'season', 'game']).agg(sv_n=('save', 'sum'), e_reb=('e_reb', 'sum'), a_reb=('a_reb', 'sum'))
G = pd.concat(list(agg.values()) + [r], axis=1).fillna({f'{c_}_{nm}': 0 for nm in ('5c5', 'sp', 'hd') for c_ in 'uxg'}).reset_index()
G['v_reb'] = G.season.map(val); G['gsax_reb'] = (G.e_reb - G.a_reb) * G.v_reb   # NaN si pas d'historique
G.loc[G.e_reb.isna() | G.v_reb.isna(), 'gsax_reb'] = np.nan
for nm in ('all', '5c5', 'sp', 'hd'): G[f'v4_{nm}'] = G[f'x_{nm}'] - G[f'g_{nm}']
G = G.rename(columns={'goalie': 'gid', 'game': 'gameId'})
# MoneyPuck
mp = pd.read_pickle(L + 'mpg_games.pkl'); mp = mp.pivot_table(index=['playerId', 'gameId'], columns='situation', values=['xGoals', 'goals', 'unblocked_shot_attempts', 'highDangerxGoals', 'highDangerGoals'], aggfunc='sum')
M = pd.DataFrame({'mp_all': mp[('xGoals', 'all')] - mp[('goals', 'all')], 'mp_5c5': mp[('xGoals', '5on5')] - mp[('goals', '5on5')],
                  'mp_hd': mp[('highDangerxGoals', 'all')] - mp[('highDangerGoals', 'all')], 'mpu_all': mp[('unblocked_shot_attempts', 'all')],
                  'mpu_5c5': mp[('unblocked_shot_attempts', '5on5')]}).reset_index().rename(columns={'playerId': 'gid'})
M['mp_sp'] = M.mp_all - M.mp_5c5; M['mpu_sp'] = M.mpu_all - M.mpu_5c5
G = G.merge(M, on=['gid', 'gameId'], how='outer')
G['season'] = G.season.fillna(G.gameId // 1000000).astype(int)
G.to_pickle(L + 'gardiens_B/gg.pkl')
print(G.shape); print(G.groupby('season')[['v4_all', 'mp_all', 'gsax_reb', 'u_all', 'mpu_all']].agg(['count', 'sum']).round(0).to_string())
print('valeur rebond', {k: round(v, 3) for k, v in val.items()})
