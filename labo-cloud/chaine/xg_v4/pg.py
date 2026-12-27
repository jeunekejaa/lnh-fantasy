"""Table joueur x match du xG V4 -> lab/xg_v4/player_games.pkl
Colonnes : pid, season, gameId, teamId, ixg, ishots, igoals, a1, a2, ongf, onga, onxgf, onxga, toi (+ toi_ev, toi_pp, toi_sh, pos, sans_presences).
- ixg / onxgf / onxga : xg_cal (niveau recale, sert a mesurer les chances ; post.py), TOUS les tirs non bloques (filet desert compris), toutes situations.
- igoals, a1, a2 : points officiels (jm_*.parquet, issus des buts du play-by-play). ishots : tirs non bloques du joueur.
- ongf / onga / onxgf / onxga : patineur sur la glace (listes F0-F5 / A0-A5 de build.py). Match sans presences -> NaN (manquant, pas 0).
- toi : secondes (comme jm_*.parquet). Usage : pg.py [annee_fin]"""
import sys, numpy as np, pandas as pd
from paths import OUT
Y = range(2012, int(sys.argv[1]) + 1 if len(sys.argv) > 1 else 2027)
s = pd.read_parquet(OUT / 'xg_final.parquet') if (OUT / 'xg_final.parquet').exists() else None
if s is None: from post import post; s = post(Y)
s = s[s.season.isin(list(Y))]
J = pd.concat([pd.read_parquet(OUT / f'jm_{y}.parquet') for y in Y if (OUT / f'jm_{y}.parquet').exists()], ignore_index=True)
X = s.xg_cal.astype('float64')
ind = pd.DataFrame({'game': s.game, 'pid': s.shooter, 'x': X, 'n': 1}).query('pid > 0').groupby(['game', 'pid']).agg(ixg=('x', 'sum'), ishots=('n', 'sum'))
def onice(P):
    L = pd.concat([pd.DataFrame({'game': s.game.values, 'pid': s[f'{P}{i}'].values, 'g': s.goal.values, 'x': X.values}) for i in range(6)], ignore_index=True)
    return L[L.pid > 0].groupby(['game', 'pid']).agg(g=('g', 'sum'), x=('x', 'sum'))
F = onice('F').rename(columns={'g': 'ongf', 'x': 'onxgf'}); A = onice('A').rename(columns={'g': 'onga', 'x': 'onxga'})
# matchs ou les presences manquent (aucun patineur repere sur les tirs) : sur-glace manquant
nop = s.groupby('game').F0.max().eq(0); nop = set(nop[nop].index)
T = J.rename(columns={'game': 'gameId', 'team': 'teamId', 'G': 'igoals', 'A1': 'a1', 'A2': 'a2'})
T = T[T.pos != 'G'].set_index(['gameId', 'pid'])
for D_ in (ind, F, A): T = T.join(D_.rename_axis(['gameId', 'pid']), how='left')
shot_games = set(s.game.unique()); has = T.index.get_level_values(0).isin(list(shot_games))
for c in ('ixg', 'ishots'): T[c] = T[c].where(~has | T[c].notna(), 0.0)          # match avec tirs : 0 tir = 0 (vrai zero)
for c in ('ongf', 'onga', 'onxgf', 'onxga'):
    T[c] = T[c].where(~has | T[c].notna(), 0.0)
    T.loc[T.index.get_level_values(0).isin(list(nop)), c] = np.nan
T = T.reset_index(); T['sans_presences'] = T.gameId.isin(list(nop))
cols = ['pid', 'season', 'gameId', 'teamId', 'ixg', 'ishots', 'igoals', 'a1', 'a2', 'ongf', 'onga', 'onxgf', 'onxga', 'toi', 'toi_ev', 'toi_pp', 'toi_sh', 'pos', 'date', 'sans_presences']
T = T[cols]; T.to_pickle(OUT / 'player_games.pkl')
print('player_games V4 :', len(T), 'lignes,', T.gameId.nunique(), 'matchs, saisons', T.season.min(), '-', T.season.max(), '| sans presences', round(T.sans_presences.mean(), 4))
print('controles : somme ixg / buts officiels', round(T.ixg.sum() / T.igoals.sum(), 3), '| ongf/onga', round(T.ongf.sum() / T.onga.sum(), 3), '| onxgf/onxga', round(T.onxgf.sum() / T.onxga.sum(), 3))
print(T.groupby('season').agg(matchs=('gameId', 'nunique'), ixg=('ixg', 'sum'), buts=('igoals', 'sum')).round(0).to_string())
