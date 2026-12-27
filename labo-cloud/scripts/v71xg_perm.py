"""Importance par permutation des variables xG (saison test 2024) : modèle FP total, modèles g et sog."""
import os, numpy as np, pandas as pd
src = open('/home/claude/scripts/v71xg_perstat.py').read().split('for s in TEST:')[0]
exec(src)
s = 2024
fac = factors(s); LF = lgfeat(D, fac)[['lg1', 'ppg1']]
X = pd.concat([D, nhle(D, fac), LF], axis=1); XF = ['xgp1', 'xp1', 'xgp2', 'xp2']
X['lg1'] = X['lg1'].where(X['lg1'] >= 0, np.nan)
tr = ((D['season'] < s) & (D['gp'] >= 20)).values; te = ((D['season'] == s) & (D['gp'] >= 20)).values; w = D.loc[tr, 'gp']
usable = lambda fs: [f for f in fs if X.loc[tr, f].nunique(dropna=True) > 1]
feats = usable(BASE + XF + VAC + V6 + ['lg1', 'ppg1']); cat = [feats.index('lg1')]
rng = np.random.default_rng(0)
out = {}
for nm, y in [('FP', 'fpg'), ('g', 'y_g'), ('sog', 'y_sog'), ('a', 'y_a')]:
    m = mkc('absolute_error' if nm == 'FP' else 'squared_error', cat); m.fit(X.loc[tr, feats], D.loc[tr, y], sample_weight=w)
    Xt = X.loc[te, feats].copy(); yt = D.loc[te, y].values; wt = D.loc[te, 'gp'].values
    b0 = np.average(np.abs(m.predict(Xt) - yt), weights=wt); imp = {}
    for f in [f for f in feats if f in XG_F] + ['fpg1', 'g1', 'sog1', 'a1']:
        d = []
        for _ in range(3):
            Xp = Xt.copy(); Xp[f] = rng.permutation(Xp[f].values); d.append(np.average(np.abs(m.predict(Xp) - yt), weights=wt) - b0)
        imp[f] = 100 * np.mean(d) / b0
    out[nm] = pd.Series(imp)
R = pd.DataFrame(out); R.to_pickle('/home/claude/lab/v71xg/perm' + ('' if VAR == 'xg' else '_xa') + '.pkl')
for c in R: print(c, R[c].sort_values(ascending=False).head(8).round(2).to_dict())
