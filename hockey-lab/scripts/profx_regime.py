"""Professeur Xavier en cours de saison — k adaptatif (régularité) et changements de régime (temps de glace), validation chronologique stricte.
Base d'avant-saison : v6 stat par stat (la même pour toutes les versions).
X0 = app actuelle (cœur) : base × (glace cette saison ÷ glace l'an passé)^0,5 sur B, A, tirs, MEÉ, TB ; puis (k·base + réel)/(k + n).
X1 = X0 + k × (dispersion du joueur l'an passé ÷ médiane)^a, a appris sur les saisons passées.
X2 = X0 + k × (1 − c) quand ses 10 derniers matchs diffèrent de 2 min ou plus de sa glace de l'an passé, c appris (0 ; 0,15 ; 0,3 ; 0,5).
X3 = X1 + X2.
Réglages appris uniquement sur les saisons précédant la saison jugée. Saisons jugées : 2018-19 à 2025-26."""
import numpy as np, pandas as pd
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
V = pd.read_pickle('/home/claude/lab/v6_stats.pkl'); V = V[V.season.between(2016, 2025)].copy()
for c in ST: V['b_' + c] = V['s_' + c] * (V['pE'] / V['pC']).clip(.5, 1.5)
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); sk = sk[sk.season.between(2015, 2025)].sort_values(['pid', 'season', 'gameDate'])
sk['toi'] = sk['toi'] / 60
# l'an passé : glace moyenne et dispersion par stat (variance ÷ moyenne, 20 matchs et plus)
LY = sk.groupby(['pid', 'season']).agg(toi_ly=('toi', 'mean'), n_ly=('toi', 'size'), **{f'm_{c}': (c, 'mean') for c in ST}, **{f'v_{c}': (c, 'var') for c in ST}).reset_index()
for c in ST: LY['disp_' + c] = (LY['v_' + c] / LY['m_' + c]).where((LY.n_ly >= 20) & (LY['m_' + c] > 0.02))
LY['season'] += 1
CK = [5, 10, 20, 30, 50]; rows = []
G = sk[sk.season.between(2016, 2025)].merge(V[['season', 'pid']], on=['season', 'pid'])
for (s, p), d in G.groupby(['season', 'pid']):
    v = d[ST].values; t = d['toi'].values; N = len(v); cs = np.vstack([np.zeros(len(ST)), np.cumsum(v, 0)]); ct = np.concatenate([[0], np.cumsum(t)])
    for n in CK:
        if N - n < 10: continue
        l10 = (ct[n] - ct[max(0, n - 10)]) / min(10, n)
        rows.append([s, p, n, N - n, ct[n] / n, l10] + list(cs[n]) + list((cs[-1] - cs[n]) / (N - n)))
O = pd.DataFrame(rows, columns=['season', 'pid', 'n', 'm', 'toi_n', 'toi_l10'] + ['o_' + c for c in ST] + ['r_' + c for c in ST])
O = O.merge(V[['season', 'pid', 'grp'] + ['b_' + c for c in ST]], on=['season', 'pid']).merge(LY[['pid', 'season', 'toi_ly'] + ['disp_' + c for c in ST]], on=['pid', 'season'], how='left')
O['r_fp'] = sum(SC[c] * O['r_' + c] for c in ST)
role = ((O.toi_n / O.toi_ly).clip(.6, 1.6) ** 0.5).fillna(1.0)
for c in ST: O['bb_' + c] = O['b_' + c] * (role if c in ('g', 'a', 'sog', 'hit', 'blk') else 1.0)
for c in ST: O['dr_' + c] = (O['disp_' + c] / O.groupby('n')['disp_' + c].transform('median')).clip(.5, 2).fillna(1.0)
O['shift'] = (O.toi_l10 - O.toi_ly).abs() >= 2.0
O.loc[O.toi_ly.isna(), 'shift'] = False
print('situations :', len(O), '· avec changement de rôle (±2 min sur 10 matchs) :', f'{O["shift"].mean():.1%}', flush=True)
KG = [2, 5, 10, 15, 20, 30, 40, 50, 60, 80, 100, 150, 200]; AG = [0, .25, .5, .75, 1.0]; CG = [0, .15, .3, .5]
def pred(d, c, k, a=0.0, cc=0.0):
    ke = k * d['dr_' + c] ** a * np.where(d['shift'], 1 - cc, 1.0)
    return (ke * d['bb_' + c] + d['o_' + c]) / (ke + d['n'])
def err(d, c, **kw): return np.average((pred(d, c, **kw) - d['r_' + c]) ** 2, weights=d['m'])
TEST = list(range(2018, 2026)); out = []
for s in TEST:
    tr = O[O.season < s]; te = O[O.season == s].copy(); prm = {}
    for c in ST:
        k = min(KG, key=lambda k: err(tr, c, k=k))
        a = min(AG, key=lambda a: err(tr, c, k=k, a=a))
        cc = min(CG, key=lambda cc: err(tr, c, k=k, cc=cc))
        a3, c3 = min(((a_, c_) for a_ in AG for c_ in CG), key=lambda x: err(tr, c, k=k, a=x[0], cc=x[1]))
        prm[c] = (k, a, cc, a3, c3)
        te['X0_' + c] = pred(te, c, k); te['X1_' + c] = pred(te, c, k, a=a); te['X2_' + c] = pred(te, c, k, cc=cc); te['X3_' + c] = pred(te, c, k, a=a3, cc=c3)
    for X in ['X0', 'X1', 'X2', 'X3']: te[X] = sum(SC[c] * te[f'{X}_{c}'] for c in ST)
    out.append(te); print(s, {c: prm[c] for c in ('g', 'a', 'sog', 'hit', 'blk')}, flush=True)
R = pd.concat(out); XS = ['X0', 'X1', 'X2', 'X3']
LAB = {'X0': 'X0 app', 'X1': 'X1 régularité', 'X2': 'X2 régime', 'X3': 'X3 les deux'}
mae = lambda d, X: np.average((d[X] - d.r_fp).abs(), weights=d.m)
print('\n=== Erreur moyenne (FP/match du reste de la saison) selon le moment ===')
print(f'{"":10s}' + ''.join(f'{LAB[X]:>16s}' for X in XS))
for n in CK: d = R[R.n == n]; print(f'{n:3d} matchs ' + ''.join(f'{mae(d, X):16.4f}' for X in XS))
d = R; print(f'{"tous":10s}' + ''.join(f'{mae(d, X):16.4f}' for X in XS))
jump = R.toi_l10 - R.toi_ly
print('\n=== Sous-groupes (tous moments confondus) ===')
for lab, m in [('promus (+2 min ou plus)', jump >= 2), ('rétrogradés (−2 min ou plus)', jump <= -2), ('rôle stable (±1 min)', jump.abs() <= 1),
               ('très réguliers (tirs)', R.dr_sog <= .8), ('très irréguliers (tirs)', R.dr_sog >= 1.25)]:
    x = R[m]; print(f'  {lab:30s} n={len(x):5d} ' + ' · '.join(f'{LAB[X]} {mae(x, X):.4f}' for X in XS))
print('\n=== Saisons gagnées contre X0 (sur 8) ===')
for X in XS[1:]: print(f'  {LAB[X]} : {int(R.groupby("season").apply(lambda d: mae(d, X) < mae(d, "X0")).sum())}/8')
rng = np.random.default_rng(0); keys = R[['season', 'pid']].drop_duplicates().values; I = {tuple(k): g.index for k, g in R.reset_index(drop=True).groupby(['season', 'pid'])}
R = R.reset_index(drop=True); E = {X: ((R[X] - R.r_fp).abs() * R.m).values for X in XS}; W = R.m.values; pids = R.pid.unique()
byp = {p: g.index.values for p, g in R.groupby('pid')}
print('\n=== Rééchantillonnage par joueur (1000 fois) : écart d\'erreur avec X0, IC 95 % ===')
for X in XS[1:]:
    dd = []
    for _ in range(1000):
        ii = np.concatenate([byp[p] for p in rng.choice(pids, len(pids))]); dd.append((E[X][ii].sum() - E['X0'][ii].sum()) / W[ii].sum())
    dd = np.array(dd); print(f'  {LAB[X]} − X0 : {dd.mean():+.5f} [{np.percentile(dd, 2.5):+.5f} ; {np.percentile(dd, 97.5):+.5f}] · P(meilleur) = {(dd < 0).mean():.3f}')
R.to_pickle('/home/claude/lab/profx_regime.pkl')
