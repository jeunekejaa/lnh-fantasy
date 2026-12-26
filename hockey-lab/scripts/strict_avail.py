"""Moteur v5 d'avant-saison, sans analystes. Validation : chaque saison test est prédite par un modèle entraîné sans elle.
Variantes (ablation) : A = v4 avec 2010-2025 ; B = A + postes libérés / rang dans l'équipe ; C = B en stat par stat ; E = moyenne de B et C.
"""
import sys, json; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
from sklearn.ensemble import HistGradientBoostingRegressor as HGB

SC = L.SC; ST = list(SC)
sk = L.load()
T = sk.groupby(['season', 'pid']).agg(gp=('fp', 'size'), fp=('fp', 'sum'), grp=('grp', 'first'), team0=('team', 'first'), team=('team', 'last'),
                                      **{c: (c, 'sum') for c in ST + ['toi', 'pptoi', 'tpp', 'att']}).reset_index()
T['fpg'] = T['fp'] / T['gp']; T['toig'] = T['toi'] / T['gp'] / 60; T['ppsh'] = (T['pptoi'] / T['tpp']).where(T['tpp'] > 0)
C = json.load(open('/home/claude/lab/careers.json')); R = pd.read_pickle('/home/claude/lab/career_rows.pkl') if False else None
# lignes de carrière (toutes ligues) — reconstruites pour inclure les nouveaux joueurs
rows = [(int(p), int(str(s)[:4]), lg, gp, g, a) for p, v in C.items() for s, lg, gt, gp, g, a in v['st']]
R = pd.DataFrame(rows, columns=['pid', 'y', 'lg', 'gp', 'g', 'a']).groupby(['pid', 'y', 'lg'], as_index=False).sum()
NHL = R[R['lg'] == 'NHL'].set_index(['pid', 'y']); XR = R[R['lg'] != 'NHL']
XK = {k: d[['lg', 'gp', 'g', 'a']].values for k, d in XR.groupby(['pid', 'y'])}

# ---- variables LNH des 3 saisons passées
F = T[['season', 'pid', 'grp', 'gp', 'fpg', 'team0'] + ST].copy()
for c in ST: F['y_' + c] = F[c] / F['gp']           # cibles stat par stat
F = F.drop(columns=ST).set_index(['season', 'pid'])
for k in (1, 2, 3):
    l = T.copy(); l['season'] += k; l = l.set_index(['season', 'pid'])
    F[f'gp{k}'] = l['gp']; F[f'fpg{k}'] = l['fpg']; F[f'toi{k}'] = l['toig']; F[f'pp{k}'] = l['ppsh']; F[f'att{k}'] = l['att'] / l['gp']
    for c in ST: F[f'{c}{k}'] = l[c] / l['gp']
    if k == 1: F['team1'] = l['team']
F = F.reset_index()
# ---- v6 : carrière au-delà des 3 dernières saisons (saisons manquées, vedettes établies, expérience)
TT = T[T['gp'] >= 10].sort_values(['pid', 'season'])
car = {}
for p, g in TT.groupby('pid'):
    car[p] = (g['season'].values, g['gp'].values, g['fpg'].values, g[ST].values / g['gp'].values[:, None])
allT = T.groupby('pid')['season'].apply(lambda x: set(x)).to_dict(); gpT = T.set_index(['pid', 'season'])['gp'].to_dict()
cols = {k: [] for k in ['last_fpg', 'last_gap', 'car_best', 'n_elite', 'car_fpg6', 'car_gp'] + ['last_' + c for c in ST]}
for p, s in zip(F['pid'], F['season']):
    v = car.get(p); m = (v[0] < s) if v is not None else None
    if v is None or not m.any():
        for k in cols: cols[k].append(np.nan)
        continue
    se, gp, fp, rt = v[0][m], v[1][m], v[2][m], v[3][m]
    cols['last_fpg'].append(fp[-1]); cols['last_gap'].append(s - se[-1])
    big = gp >= 40; cols['car_best'].append(fp[big].max() if big.any() else np.nan); cols['n_elite'].append(int(((fp >= 3.0) & big).sum()))
    k6 = slice(-6, None); cols['car_fpg6'].append(np.average(fp[k6], weights=gp[k6]))
    cols['car_gp'].append(sum(gpT.get((p, y), 0) for y in allT.get(p, ()) if y < s))
    for i, c in enumerate(ST): cols['last_' + c].append(rt[-1, i])
for k, v in cols.items(): F[k] = v
V6 = list(cols)
F['D'] = (F['grp'] == 'D').astype(int); F['moved'] = (F['team1'].notna() & (F['team1'] != F['team0'])).astype(float)
def age(p, s):
    b = C.get(str(p), {}).get('b'); return (s - int(b[:4]) - (1 if b[5:7] >= '09' else 0) + 0.0) if b else np.nan
F['age'] = [age(p, s) for p, s in zip(F['pid'], F['season'])]
c_ = [C.get(str(p), {}) for p in F['pid']]
F['pick'] = [c.get('pick') or np.nan for c in c_]; F['dyrs'] = [s - c['dy'] if c.get('dy') else np.nan for s, c in zip(F['season'], c_)]
F['h'] = [c.get('h') or np.nan for c in c_]; F['wt'] = [c.get('w') or np.nan for c in c_]

# ---- postes libérés : joueurs de l'équipe la saison passée (20 MJ et plus avec elle) partis ; arrivées ; rang dans l'équipe
ly = T[T['gp'] >= 20][['season', 'pid', 'team', 'grp', 'toig', 'ppsh', 'fpg']].copy(); ly['season'] += 1   # « l'an passé » de la saison s
cur = T[['season', 'pid', 'team0']]
lyc = ly.merge(cur, on=['season', 'pid'], how='left')              # où est-il cette saison ? (NaN = plus dans la LNH)
dep = lyc[lyc['team0'] != lyc['team']]                               # parti de son équipe de l'an passé
V = dep.groupby(['season', 'team', 'grp']).agg(dep_toi=('toig', 'sum'), dep_pp=('ppsh', 'sum'), dep_fp=('fpg', 'sum')).reset_index()
arr = lyc[(lyc['team0'].notna()) & (lyc['team0'] != lyc['team'])]   # arrivé d'une autre équipe
A_ = arr.groupby(['season', 'team0', 'grp']).agg(arr_toi=('toig', 'sum'), arr_pp=('ppsh', 'sum'), arr_fp=('fpg', 'sum')).reset_index().rename(columns={'team0': 'team'})
F = F.merge(V.rename(columns={'team': 'team0'}), on=['season', 'team0', 'grp'], how='left').merge(A_.rename(columns={'team': 'team0'}), on=['season', 'team0', 'grp'], how='left')
for c in ['dep_toi', 'dep_pp', 'dep_fp', 'arr_toi', 'arr_pp', 'arr_fp']: F[c] = F[c].fillna(0)
F['net_toi'] = F['dep_toi'] - F['arr_toi']; F['net_pp'] = F['dep_pp'] - F['arr_pp']
# rang du joueur dans son équipe de cette saison (temps de jeu et part d'AN de l'an passé, joueurs connus de l'équipe)
rk = F[['season', 'pid', 'team0', 'grp', 'toi1', 'pp1']].copy()
rk['r_toi'] = rk.groupby(['season', 'team0', 'grp'])['toi1'].rank(ascending=False, method='min')
rk['r_pp'] = rk.groupby(['season', 'team0'])['pp1'].rank(ascending=False, method='min')
F = F.merge(rk[['season', 'pid', 'r_toi', 'r_pp']], on=['season', 'pid'], how='left')

# ---- matchs préparatoires (2016+)
PR = pd.read_csv('/home/claude/lab/pre_players.csv'); PR = PR[PR['toi'] > 0]
PA = PR.groupby(['y', 'pid']).agg(pre_gp=('toi', 'size'), pre_toi=('toi', 'mean'), pre_g=('g', 'sum'), pre_a=('a', 'sum'), pre_sog=('sog', 'sum')).reset_index()
PA['pre_pts'] = (PA['pre_g'] + PA['pre_a']) / PA['pre_gp']; PA['pre_sogpg'] = PA['pre_sog'] / PA['pre_gp']; PA['pre_toi'] /= 60
F = F.merge(PA.rename(columns={'y': 'season'})[['season', 'pid', 'pre_gp', 'pre_toi', 'pre_pts', 'pre_sogpg']], on=['season', 'pid'], how='left')
F['pre_ratio'] = F['pre_toi'] / F['toi1']

# ---- équivalents LNH (facteurs par ligue appris sans la saison test)
def factors(excl):
    x = XR[XR['gp'] >= 15].copy(); k = list(zip(x['pid'], x['y'] + 1)); m = np.array([q in NHL.index for q in k]) & (x['y'] + 1 < excl).values
    x = x[m].copy(); kk = list(zip(x['pid'], x['y'] + 1))
    x['n_gp'] = [NHL.loc[q, 'gp'] for q in kk]; x['n_p'] = [NHL.loc[q, 'g'] + NHL.loc[q, 'a'] for q in kk]; x = x[x['n_gp'] >= 20]
    return {lg: (d['n_p'] / d['n_gp']).sum() / ((d['g'] + d['a']) / d['gp']).sum() for lg, d in x.groupby('lg') if len(d) >= 25}
def nhle(Fr, fac):
    out = {f'{n}{k}': [] for k in (1, 2) for n in ('xgp', 'xp')}
    for p, s in zip(Fr['pid'], Fr['season']):
        for k in (1, 2):
            v = XK.get((p, s - k)); gp = pts = 0
            if v is not None:
                for lg, g_, g, a in v: gp += g_; pts += (g + a) * fac.get(lg, 0.2)
            out[f'xgp{k}'].append(gp); out[f'xp{k}'].append(pts / gp if gp >= 10 else np.nan)
    return pd.DataFrame(out, index=Fr.index)

D = F[(F['season'] >= 2011) & (F['gp'] >= 20) & (F['season'] != 2012)].copy()      # 2012-13 : saison écourtée (lock-out), gardée comme historique seulement
G = pd.read_pickle('/home/claude/lab/gafdiag.pkl')[['season', 'pid', 'gaf']]
D = D.merge(G, on=['season', 'pid'], how='left')
BASE = ['D', 'age', 'moved', 'pick', 'dyrs', 'h', 'wt'] + [f'{n}{k}' for k in (1, 2, 3) for n in ['gp', 'fpg', 'toi', 'pp', 'att'] + ST] + \
       ['pre_gp', 'pre_toi', 'pre_pts', 'pre_sogpg', 'pre_ratio']
VAC = ['dep_toi', 'dep_pp', 'dep_fp', 'arr_toi', 'arr_pp', 'arr_fp', 'net_toi', 'net_pp', 'r_toi', 'r_pp']
mk = lambda loss='absolute_error', seed=0: HGB(max_iter=400, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=40, loss=loss, random_state=seed)

import os
TEST = list(range(2016, 2026))
tg = pd.read_pickle('/home/claude/lab/tg.pkl'); GS = tg.groupby(['season', 'team']).size().groupby('season').median().to_dict()   # matchs par équipe et par saison
def bse(Z):
    num = sum(Z[f'fpg{k}'].fillna(0) * Z[f'gp{k}'].fillna(0) * w for k, w in ((1, 1), (2, .5), (3, .25)))
    den = sum(Z[f'gp{k}'].fillna(0) * w for k, w in ((1, 1), (2, .5), (3, .25)))
    return np.where(den >= 20, num / den.where(den > 0, 1), np.nan)
F['base'] = bse(F); D['base'] = bse(D)
F['G'] = F['season'].map(GS)
for k in (1, 2, 3): F[f'sh{k}'] = F[f'gp{k}'] / (F['season'] - k).map(GS)
F['share'] = F['gp'] / F['G']; F['sh_avg'] = (F[['sh1', 'sh2', 'sh3']] * [1, .5, .25]).sum(axis=1) / F[['sh1', 'sh2', 'sh3']].notna().mul([1, .5, .25]).sum(axis=1).replace(0, np.nan)
F['n_hist'] = F[['sh1', 'sh2', 'sh3']].notna().sum(axis=1); F['sh_min'] = F[['sh1', 'sh2', 'sh3']].min(axis=1)
F['hit1r'] = F['hit1']; F['D_'] = (F['grp'] == 'D').astype(int)
AV = {'B1': ['sh1', 'sh2', 'sh3', 'sh_avg', 'n_hist', 'sh_min'], 'B2': ['sh1', 'sh2', 'sh3', 'sh_avg', 'n_hist', 'sh_min', 'age'],
      'B3': ['sh1', 'sh2', 'sh3', 'sh_avg', 'n_hist', 'sh_min', 'age', 'D_', 'toi1', 'hit1r', 'blk1', 'car_gp', 'last_gap', 'fpg1', 'pp1']}
OUT = '/home/claude/lab/avail_parts'; os.makedirs(OUT, exist_ok=True)
for s in TEST:
    if os.path.exists(f'{OUT}/{s}.pkl'): continue
    fac = factors(s); XD = pd.concat([D, nhle(D, fac)], axis=1); XD['base'] = D['base']
    Ft = F[F['season'] == s].copy()        # tous les joueurs de la saison, même ceux qui ont peu joué (blessés)
    XT = pd.concat([Ft, nhle(Ft, fac)], axis=1); XF = ['xgp1', 'xp1', 'xgp2', 'xp2']
    tr = (D['season'] < s).values; w = D.loc[tr, 'gp']
    usable = lambda fs, Xx, m: [f for f in fs if Xx.loc[m, f].nunique(dropna=True) > 1]
    feats = usable(BASE + XF + VAC + V6, XD, tr)
    m = mk(); m.fit(XD.loc[tr, feats], D.loc[tr, 'fpg'], sample_weight=w); pb = m.predict(XT[feats])
    pc = np.zeros(len(Ft))
    for c in ST:
        m = mk('squared_error'); m.fit(XD.loc[tr, feats], D.loc[tr, 'y_' + c], sample_weight=w); pc += SC[c] * np.clip(m.predict(XT[feats]), 0, None)
    Ft['v6'] = 0.5 * pb + 0.5 * pc
    fR = usable(BASE + XF + VAC + V6 + ['base'], XD, tr); hb = D['base'].notna().values
    m = mk('squared_error'); m.fit(XD.loc[tr & hb, fR], (D['fpg'] - D['base'])[tr & hb], sample_weight=D.loc[tr & hb, 'gp'])
    XT['base'] = Ft['base']; pr = Ft['base'].values + m.predict(XT[fR]); Ft['v7'] = np.where(Ft['base'] >= 3.5, pr, Ft['v6'])
    # disponibilité : part des matchs de l'équipe joués, apprise sur les saisons passées (tous les joueurs-saisons, même < 20 MJ)
    trA = (F['season'] < s) & (F['season'] >= 2011) & F['sh1'].notna() & (F['season'] != 2012)
    for tag, fs in AV.items():
        fs2 = [f for f in fs if F.loc[trA, f].nunique(dropna=True) > 1]
        ma = HGB(max_iter=300, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=60, loss='squared_error', random_state=0)
        ma.fit(F.loc[trA, fs2], F.loc[trA, 'share'].clip(0, 1)); Ft[tag] = np.clip(ma.predict(Ft[fs2]), 0.05, 1)
    Ft['APP'] = np.clip(0.70 + 0.12 * Ft['sh1'].fillna(0.6), 0, 1)       # règle actuelle de l'app (base d'avant-saison)
    Ft[['season', 'pid', 'grp', 'gp', 'G', 'share', 'fpg', 'fpg1', 'fpg2', 'age', 'sh1', 'sh_avg', 'base', 'v6', 'v7', 'B1', 'B2', 'B3', 'APP']].to_pickle(f'{OUT}/{s}.pkl')
    print('saison', s, 'faite', len(Ft), flush=True)
print('ok')
