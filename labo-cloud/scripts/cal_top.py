"""Correction des supervedettes dans v6, testée hors échantillon (chaque saison corrigée avec un réglage appris sur les autres).
Variante T : v6 + β × max(0, v6 − t)                 (on étire le haut de l'échelle)
Variante E : v6 + β × (moyenne de carrière − v6) pour les joueurs dont le sommet de carrière ≥ s  (on croit davantage le passé des élites)
"""
import numpy as np, pandas as pd
V = pd.read_pickle('/home/claude/lab/v6_stats.pkl').dropna(subset=['pE']).copy()
V['v6'] = V['pE']; S = sorted(V.season.unique()); print('saisons :', S, 'joueurs :', len(V))
V['rk'] = V[V.gp1 >= 40].groupby('season')['fpg1'].rank(ascending=False); V['rk'] = V['rk'].fillna(999)
def fT(d, t, b): return d.v6 + b * np.maximum(0, d.v6 - t)
def fE(d, s, b): return d.v6 + b * np.where(d.car_best.fillna(0) >= s, d.car_fpg6.fillna(d.v6) - d.v6, 0)
GRID = {'T': [(t, b) for t in (3.0, 3.5, 4.0, 4.5) for b in np.arange(0, 1.01, .05)], 'E': [(s, b) for s in (4.0, 4.5, 5.0) for b in np.arange(0, 1.01, .05)]}
F = {'T': fT, 'E': fE}
for k in 'TE':
    V['p' + k] = np.nan
    for s in S:
        tr = V[V.season != s]; best = min(GRID[k], key=lambda g: np.average((F[k](tr, *g) - tr.fpg).abs(), weights=tr.gp))
        m = V.season == s; V.loc[m, 'p' + k] = F[k](V[m], *best)
        if s == S[-1]: print(f'  réglage {k} (dernier apprentissage) : {best[0]}, β = {best[1]:.2f}')
def rep(lab, x):
    print(f'{lab:24s} n={len(x):4d} · réel {x.fpg.mean():.2f} | ' + ' | '.join(f'{c}: biais {(x[c]-x.fpg).mean():+.2f} err {(x[c]-x.fpg).abs().mean():.3f}' for c in ['v6', 'pT', 'pE']))
print()
rep('tous', V)
for a, b in [(1, 5), (6, 15), (16, 30), (31, 60), (61, 150)]: rep(f'top {a}-{b} de l\'an passé', V[V.rk.between(a, b)])
print('\nCorrélation de rang par saison (moyenne) :', {c: round(V.groupby('season').apply(lambda d: d[c].rank().corr(d.fpg.rank())).mean(), 4) for c in ['v6', 'pT', 'pE']})
print('FP/m réel des 15 premiers choisis (moyenne) :', {c: round(V.groupby('season').apply(lambda d: d.nlargest(15, c).fpg.mean()).mean(), 3) for c in ['v6', 'pT', 'pE']})
print('FP/m réel des 150 premiers choisis (moyenne) :', {c: round(V.groupby('season').apply(lambda d: d.nlargest(150, c).fpg.mean()).mean(), 3) for c in ['v6', 'pT', 'pE']})
for c in ['pT', 'pE']:
    w = V.groupby('season').apply(lambda d: (np.average((d[c] - d.fpg).abs(), weights=d.gp) < np.average((d.v6 - d.fpg).abs(), weights=d.gp)))
    t5 = V[V.rk <= 5].groupby('season').apply(lambda d: (d[c] - d.fpg).abs().mean() < (d.v6 - d.fpg).abs().mean())
    print(f'{c} bat v6 : saisons (tous) {int(w.sum())}/{len(w)} · saisons (top 5) {int(t5.sum())}/{len(t5)}')
V.to_pickle('/home/claude/lab/cal_top.pkl')
