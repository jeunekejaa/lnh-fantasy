# j3 (A_strange_prod) diagnostic : (1) ecart Strange - Xavier par saison (historique, n = 10 et 20) pour situer 2026-27 ;
# (2) 2026-27 : Strange sans chaque famille (ridge re-entraine 2018-2025 sans la famille). Diagnostic seulement, pas un re-reglage.
import numpy as np, pandas as pd, pickle, sys
sys.path.insert(0, '/home/claude/scripts'); from famtest import mk
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
L = '/home/claude/lab/'; OUTD = L + 'jan3/A_strange_prod/'
Q = pd.read_pickle(OUTD + 'Q_v3_train.pkl'); FIN = pickle.load(open(OUTD + 'ridge_prod.pkl', 'rb')); V = pd.read_pickle(OUTD + 'verif_2026.pkl')
fit = lambda tr, cols, x0c: make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50)).fit(mk(tr, cols), tr.r_fp - tr[x0c], ridge__sample_weight=tr.m)
rows = []
for s in range(2018, 2026):
    tr = Q[(Q.season < s)]; te = Q[(Q.season == s) & Q.n.isin([10, 20])].copy()
    for nm in ('strange', 'xavier'):
        _, cols, x0c = FIN[nm]; te[nm] = te[x0c] + fit(tr, cols, x0c).predict(mk(te, cols))
    W = te.m; d = ((te.strange - te.r_fp).abs() - (te.xavier - te.r_fp).abs()) * W
    rows.append((s, d.sum() / W.sum()))
W = V.m; d26 = (((V.strange - V.y).abs() - (V.xavier - V.y).abs()) * W).sum() / W.sum()
print('Strange - Xavier par saison (n = 10 et 20, FP/match) :', ' '.join(f'{s}:{x:+.4f}' for s, x in rows), f'| 2026-27 (a ce jour) : {d26:+.4f}')
_, BS, _ = FIN['strange']; tr = Q[Q.season.between(2018, 2025)]
FAM = {'xG (fin, onl)': ['fin', 'onl'], 'chance Kodo': ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car'], 'merite': ['merit_pts', 'rk_t'], 'confiance': ['rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']}
e = lambda p: ((p - V.y).abs() * W).sum() / W.sum(); ref = e(V.strange)
print(f'2026-27, Strange complet {ref:.4f} ; Xavier {e(V.xavier):.4f}')
for f, cs in FAM.items():
    cols = [c for c in BS if c not in cs]; p = V.X0sh + fit(tr, cols, 'X0sh').predict(mk(V, cols)); print(f'  sans {f:14s} {e(p):.4f} ({e(p)-ref:+.4f})')
p = V.X0sh + fit(tr, ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl'], 'X0sh').predict(mk(V, ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl']))
print(f'  formule Strange + xG seulement {e(p):.4f} ({e(p)-ref:+.4f})')
