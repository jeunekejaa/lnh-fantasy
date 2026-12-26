"""Avant-saison (type v7.1) : prévoir les FP/match de la saison suivante avec A ensemble ou A1/A2 séparés (2 saisons précédentes).
Appris sur les saisons antérieures seulement ; jugé 2019-20 à 2025-26. Joueurs avec ≥ 20 matchs les deux saisons."""
import numpy as np, pandas as pd, unicodedata
from sklearn.linear_model import Ridge
d = pd.read_csv('/home/claude/lab/hockeystats/a1a2_2016-2027.csv'); d = d[d.fichier.str.endswith('complet')]
norm = lambda s: unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper().replace('.', '').replace("'", '').strip()
d['nm'] = d.Player.map(norm); d['sea'] = d.fichier.str[:4].astype(int)
S = ['GP', 'TOI', 'G', 'A1', 'A2', 'A', 'iSF', 'ixG', 'Hits', 'BLK']
F = d.groupby(['sea', 'nm']).agg({**{k: 'sum' for k in S}, 'Position': 'first'}).reset_index()
for k in S[1:]: F['r_' + k] = F[k] / F.GP
F['fp'] = 3 * F.r_G + 2 * F.r_A + .2 * F.r_iSF + .2 * F.r_Hits + .4 * F.r_BLK
cols = ['r_' + k for k in S[1:]]
p1 = F[F.GP >= 20][['sea', 'nm', 'GP'] + cols].copy(); p1['sea'] += 1; p1 = p1.rename(columns={c: 'p1' + c for c in cols + ['GP']})
p2 = F[F.GP >= 20][['sea', 'nm', 'GP'] + cols].copy(); p2['sea'] += 2; p2 = p2.rename(columns={c: 'p2' + c for c in cols + ['GP']})
X = F[F.GP >= 20].merge(p1, on=['sea', 'nm']).merge(p2, on=['sea', 'nm'], how='left')
X['has2'] = X.p2GP.notna().astype(int)
for c in [c for c in X if c.startswith('p2r_')]: X[c] = X[c].fillna(X[c.replace('p2', 'p1')])
X['grp'] = np.where(X.Position.astype(str).str.startswith('D'), 'D', 'F')
b = lambda k: ['p1r_' + k, 'p2r_' + k]
base = sum([b(k) for k in ['G', 'iSF', 'ixG', 'Hits', 'BLK', 'TOI']], []) + ['has2']
M0, M1 = base + b('A'), base + b('A1') + b('A2')
res = []
for s in range(2019, 2026):
    for g in ['F', 'D']:
        tr, te = X[(X.sea < s) & (X.grp == g)], X[(X.sea == s) & (X.grp == g)]; r = {'sea': s, 'grp': g, 'n': len(te)}
        for nm, Fs in [('M0', M0), ('M1', M1)]:
            m = Ridge(alpha=1.0).fit(tr[Fs], tr.fp, sample_weight=tr.GP); r[nm] = np.average(np.abs(m.predict(te[Fs]) - te.fp), weights=te.GP)
        res.append(r)
R = pd.DataFrame(res)
for g in ['F', 'D']:
    x = R[R.grp == g]; print(f"{g} (n={x.n.sum()}) : A ensemble {x.M0.mean():.4f} · A1/A2 {x.M1.mean():.4f} · écart {x.M1.mean() - x.M0.mean():+.4f} FP/m · saisons gagnées {(x.M1 < x.M0).sum()}/{len(x)}")
