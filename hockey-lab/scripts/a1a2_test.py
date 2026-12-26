"""Passes principales (A1) contre secondaires (A2) : séparer A1 et A2 prévoit-il mieux les FP/match du reste de la saison ?
Données HockeyStats (toutes situations) : stats au 15 déc. (début de saison) et saison complète ; reste = complète − 15 déc.
FP partiels (sans points AN/DN, absents) : 3 G + 2 A + 0,2 tirs + 0,2 MÉ + 0,4 TB.
Modèles (ridge, attaquants et défenseurs séparés), appris sur les saisons ANTÉRIEURES seulement, jugés sur 2018-19 à 2025-26 :
 M0 = taux par match au 15 déc. (G, A, tirs, ixG, MÉ, TB, TJ) + mêmes taux saison précédente ; M1 = pareil avec A1 et A2 séparés."""
import numpy as np, pandas as pd, unicodedata
from sklearn.linear_model import Ridge
d = pd.read_csv('/home/claude/lab/hockeystats/a1a2_2016-2027.csv')
norm = lambda s: unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper().replace('.', '').replace("'", '').strip()
d['nm'] = d.Player.map(norm); d['sea'] = d.fichier.str[:4].astype(int); d['kind'] = d.fichier.str[8:]
S = ['GP', 'TOI', 'G', 'A1', 'A2', 'A', 'iSF', 'ixG', 'Hits', 'BLK']
agg = d.groupby(['sea', 'kind', 'nm']).agg({**{k: 'sum' for k in S}, 'Position': 'first'}).reset_index()
full, part = agg[agg.kind == 'complet'].set_index(['sea', 'nm']), agg[agg.kind == '15dec'].set_index(['sea', 'nm'])
X = part.join(full[S], rsuffix='_f', how='inner')
for k in S: X[k + '_r'] = X[k + '_f'] - X[k]
X = X[(X.GP >= 15) & (X.GP_r >= 15)].reset_index()
fp = lambda g, a, s, h, b: 3 * g + 2 * a + .2 * s + .2 * h + .4 * b
X['y'] = fp(X.G_r, X.A_r, X.iSF_r, X.Hits_r, X.BLK_r) / X.GP_r
for k in ['G', 'A1', 'A2', 'A', 'iSF', 'ixG', 'Hits', 'BLK', 'TOI']: X['c_' + k] = X[k] / X.GP
prev = full.reset_index(); prev = prev[prev.GP >= 20].copy(); prev['sea'] += 1
for k in ['G', 'A1', 'A2', 'A', 'iSF', 'ixG', 'Hits', 'BLK', 'TOI']: prev['p_' + k] = prev[k] / prev.GP
X = X.merge(prev[['sea', 'nm'] + [c for c in prev if c.startswith('p_')]], on=['sea', 'nm'], how='left')
X['hasp'] = X.p_G.notna().astype(int)
for c in [c for c in X if c.startswith('p_')]: X[c] = X[c].fillna(X.groupby(['sea', 'Position'])[c.replace('p_', 'c_')].transform('mean'))
X['grp'] = np.where(X.Position.astype(str).str.startswith('D'), 'D', 'F')
base = ['c_G', 'c_iSF', 'c_ixG', 'c_Hits', 'c_BLK', 'c_TOI', 'p_G', 'p_iSF', 'p_ixG', 'p_Hits', 'p_BLK', 'p_TOI', 'hasp']
M0 = base + ['c_A', 'p_A']; M1 = base + ['c_A1', 'c_A2', 'p_A1', 'p_A2']
print('joueurs-saisons :', len(X), X.groupby('sea').size().to_dict())
res = []
for s in range(2018, 2026):
    for g in ['F', 'D']:
        tr, te = X[(X.sea < s) & (X.grp == g)], X[(X.sea == s) & (X.grp == g)]
        r = {'sea': s, 'grp': g, 'n': len(te)}
        for nm, F in [('M0', M0), ('M1', M1)]:
            m = Ridge(alpha=1.0).fit(tr[F], tr.y, sample_weight=tr.GP_r); te = te.assign(**{nm: m.predict(te[F])})
            r[nm] = np.average(np.abs(te[nm] - te.y), weights=te.GP_r)
        r['prod'] = np.average(np.abs(fp(te.c_G, te.c_A, te.c_iSF, te.c_Hits, te.c_BLK) - te.y), weights=te.GP_r)
        res.append(r)
        if s == 2025: last = (m, F, g)
R = pd.DataFrame(res)
print(R.round(4).to_string(index=False))
for g in ['F', 'D']:
    x = R[R.grp == g]; print(f"{g} : erreur A ensemble {x.M0.mean():.4f} · A1/A2 séparés {x.M1.mean():.4f} · écart {x.M1.mean() - x.M0.mean():+.4f} FP/m · saisons gagnées par A1/A2 {(x.M1 < x.M0).sum()}/{len(x)}")
# poids appris (toutes saisons) : combien vaut une passe secondaire par rapport à une principale pour prévoir la suite ?
for g in ['F', 'D']:
    a = X[X.grp == g]; m = Ridge(alpha=1.0).fit(a[M1], a.y, sample_weight=a.GP_r); co = dict(zip(M1, m.coef_))
    print(g, 'coef A1 (ce début de saison)', round(co['c_A1'], 2), 'A2', round(co['c_A2'], 2), '· saison préc. A1', round(co['p_A1'], 2), 'A2', round(co['p_A2'], 2))
X.to_pickle('/home/claude/lab/hockeystats/a1a2_panel.pkl')
