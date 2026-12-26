import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
d = pd.read_pickle('/home/claude/lab/base2.pkl')
OFF = ['g', 'a', 'ppp', 'shp', 'sog']
m = d['season'].isin(L.TEST) & (d['n'] >= 5)
r = d['fp'] / d['pfp']
def look(name, s):
    s = s.reindex(d.index)
    t = pd.DataFrame({'k': s[m], 'r': r[m], 'fp': d.loc[m, 'fp'], 'p': d.loc[m, 'pfp']}).groupby('k', observed=True).agg(n=('r', 'size'), fp=('fp', 'mean'), p=('p', 'mean'))
    t['réel÷prévu'] = (t['fp'] / t['p']).round(3); print('·', name); print(t[['n', 'réel÷prévu']].T.to_string())
look('repos (jours depuis son dernier match)', d['rest'].clip(upper=5))
look('adversaire : repos', d['orest'].clip(upper=5))
look('3e match en 4 soirs', d['three4'])
look('déplacement depuis le dernier match (km)', pd.cut(d['travel'], [-1, 1, 500, 1500, 3000, 6000]))
look('fuseaux traversés depuis le dernier match (+ = vers l\'est)', d['tz'].clip(-3, 3))
look('écart avec son fuseau habituel (+ = joue à l\'est de chez lui)', d['tzhome'].clip(-3, 3))
f = lambda v: lambda dd, b: L.fp_of(dd) + sum(L.SC[c] * dd['p_' + c] * (np.exp(b * v) - 1) for c in OFF)
G = [-0.06, -0.04, -0.02, 0, 0.02, 0.04]
L.loso(d, f(d['three4'].fillna(0)), G, '3e match en 4 soirs')
L.loso(d, f((d['rest'] >= 3).astype(float)), G, 'repos de 3 jours et plus')
L.loso(d, f((d['orest'] >= 3).astype(float)), G, 'adversaire reposé 3 jours et plus')
L.loso(d, f(np.log1p(d['travel'].fillna(0) / 1000)), [-0.04, -0.03, -0.02, -0.01, 0, 0.01], 'déplacement log(1 + km/1000)')
L.loso(d, f(d['tz'].abs().fillna(0)), [-0.03, -0.02, -0.01, 0, 0.01], 'fuseaux traversés (valeur absolue)')
