import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
sk = L.load(); d = L.base(sk)
d.to_pickle('/home/claude/lab/base.pkl')
m = d['season'].isin(L.TEST) & (d['n'] >= 5)
print('lignes évaluées', int(m.sum()), '· FP moyen réel', round(d.loc[m, 'fp'].mean(), 3), '· prédit', round(d.loc[m, 'pfp'].mean(), 3))
b = L.mse_by_season(d, d['pfp'])
naive = np.where(d['n'] > 0, sum(L.SC[c] * d['c_' + c] for c in L.COMP) / d['n'].clip(lower=1), 0)
print('EQM base par saison', b.round(3).to_dict())
print('EQM saison seule  ', L.mse_by_season(d, pd.Series(naive, index=d.index)).round(3).to_dict())
print('variance du FP (plafond « on ne sait rien »)', d.loc[m].groupby('season')['fp'].var().round(3).to_dict())
# calibration de la base par tranche de prédiction
q = pd.qcut(d.loc[m, 'pfp'], 10)
print(d.loc[m].groupby(q, observed=True)[['pfp', 'fp']].mean().round(2).T)
