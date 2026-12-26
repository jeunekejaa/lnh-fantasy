import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
d = pd.read_pickle('/home/claude/lab/base2.pkl')
m = d['season'].isin(L.TEST) & (d['n'] >= 5)
x = d.loc[m, ['season', 'gameId', 'team', 'opp', 'fp', 'pfp']].copy()
x['r'] = x['fp'] - x['pfp'] * (x['fp'].sum() / x['pfp'].sum())
var = (x['r'] ** 2).mean()
# covariance moyenne entre deux coéquipiers du même match : (Σr)² − Σr² sur chaque équipe-match, ÷ nombre de paires
g = x.groupby(['gameId', 'team'])['r'].agg(['sum', 'count']); g2 = x.assign(r2=x['r'] ** 2).groupby(['gameId', 'team'])['r2'].sum()
cov_t = ((g['sum'] ** 2 - g2).sum()) / ((g['count'] * (g['count'] - 1)).sum())
# adversaires : produit des sommes des deux équipes du même match
gs = x.groupby(['gameId', 'team'])['r'].sum().reset_index()
pa = gs.merge(gs, on='gameId'); pa = pa[pa['team_x'] < pa['team_y']]
cnt = x.groupby(['gameId', 'team']).size()
pairs = (pa.apply(lambda r: cnt[(r['gameId'], r['team_x'])] * cnt[(r['gameId'], r['team_y'])], axis=1)).sum()
cov_o = (pa['r_x'] * pa['r_y']).sum() / pairs
print(f'variance d\'un joueur-match {var:.3f} · corrélation entre 2 coéquipiers {cov_t / var:+.3f} · entre 2 adversaires {cov_o / var:+.3f}')
# effet sur l'écart-type d'une semaine : alignement de 16 patineurs × 3,5 matchs ; k coéquipiers d'une même équipe LNH
rho = cov_t / var
for k in (1, 2, 3, 4, 5):
    # 16 patineurs répartis en paquets de k coéquipiers : variance = Σ σ² × (1 + (k − 1) ρ)
    print(f'  paquets de {k} coéquipiers : écart-type de la semaine × {np.sqrt(1 + (k - 1) * rho):.3f}')
