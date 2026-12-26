# Vérification de robustesse : même test avec une correction linéaire (ridge) au lieu d'arbres
import numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
exec(open('profx_signals.py').read().split("print('situations")[0])
out = []
for s in range(2018, 2026):
    tr = O[O.season < s]; te = O[O.season == s].copy()
    for X, cols in VAR.items():
        cc = cols + [f'{c}_x' for c in cols if c not in ('n', 'F')]
        def mk(d):
            D = d[cols].copy(); w = 1 / np.sqrt(d.n)
            for c in cols:
                if c not in ('n', 'F'): D[c + '_x'] = d[c] * w
            return D
        mdl = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50))
        mdl.fit(mk(tr), tr.r_fp - tr.X0, ridge__sample_weight=tr.m); te[X] = te.X0 + mdl.predict(mk(te))
    out.append(te)
R = pd.concat(out); XS = ['X0', 'XC', 'X1', 'X2', 'X3', 'X4']
for X in XS: R['e_' + X] = (R[X] - R.r_fp).abs() * R.m
print('MAE FP totaux (ridge) :', ' · '.join(f'{X} {R["e_"+X].mean():.2f}' for X in XS))
for X in XS[2:]: print(f'  {X} saisons gagnées contre XC : {sum(d["e_"+X].mean() < d["e_XC"].mean() for _, d in R.groupby("season"))}/8')
R = R.reset_index(drop=True); rng = np.random.default_rng(0)
for by in ['pid', 'season']:
    grp = {k: g.index.values for k, g in R.groupby(by)}; keys = list(grp)
    for A, B in [('X1', 'XC'), ('X1', 'X0'), ('XC', 'X0')]:
        dd = np.array([(lambda ii: R['e_'+A].values[ii].mean() - R['e_'+B].values[ii].mean())(np.concatenate([grp[k] for k in rng.choice(len(keys), len(keys)).tolist() and [keys[i] for i in rng.choice(len(keys), len(keys))]])) for _ in range(1000)])
        print(f'{by:6s} {A}-{B}: {R["e_"+A].mean()-R["e_"+B].mean():+.2f} [{np.percentile(dd,2.5):+.2f} ; {np.percentile(dd,97.5):+.2f}]')
for n, d in R.groupby('n'): print(n, ' · '.join(f'{X} {d["e_"+X].mean():.2f}' for X in ['X0','XC','X1']))
R.to_pickle('/home/claude/lab/profx_signals_ridge.pkl')
