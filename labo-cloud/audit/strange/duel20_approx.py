"""APPROXIMATION du duel « 20 matchs suivants » (duel4h perdu : kodo12/duel4_honnete.pkl et sa definition des dates figees absents ; d-1.1 historique absent).
Memes situations que le banc reste de saison (univers corrige), ridges Strange / Xavier entraines comme famtest sur r_fp (saisons < s), comme ki_11_forme.duel ;
cible = FP/match des min(20, m) matchs suivants ; erreur = moyenne |p - y| x m20 / moyenne(m20) (comme ki_11)."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strange_lib import *; from famtest import ridge, boot
src = sys.argv[1] if len(sys.argv) > 1 else 'mp'
Q = pd.read_pickle(L + f'kodo12/OF9_{src}.pkl'); Q = Q[Q.r_fp.notna()].reset_index(drop=True)
P = load_P()[['pid', 'season', 'k', 'fp']]
P['c'] = P.groupby(['pid', 'season']).fp.cumsum()
key = P.set_index(['pid', 'season', 'k']).c
def cum(p, s, k): return key.reindex(pd.MultiIndex.from_arrays([p, s, k])).values
Q['m20'] = np.minimum(20, Q.m); Q['y20'] = (cum(Q.pid, Q.season, Q.n + Q.m20) - cum(Q.pid, Q.season, Q.n)) / Q.m20
out = []
for s in range(2018, 2026):
    tr = Q[Q.season < s]; te = Q[Q.season == s].copy()
    for nm, cols, x0 in (('xavier', BX, 'X0h'), ('strange', BS, 'X0sh')):
        p = ridge(50).fit(mk(tr, cols), tr.r_fp - tr[x0], ridge__sample_weight=tr.m); te[nm] = te[x0] + p.predict(mk(te, cols))
    out.append(te)
R = pd.concat(out, ignore_index=True); w = R.m20 / R.m20.mean()
E = {k: (np.abs(R[k] - R.y20) * w).values for k in ('X0h', 'xavier', 'strange')}
print(f'{src} : {len(R)} situations 2018-2025 | app {E["X0h"].mean():.4f} | Xavier {E["xavier"].mean():.4f} | Strange {E["strange"].mean():.4f}')
d = E['strange'] - E['xavier']; lo, hi = boot(d, R.pid.values, 1000); ws = sum(d[R.season.values == s].mean() < 0 for s in range(2018, 2026))
print(f'   Strange - Xavier {d.mean():+.4f} [{lo:+.4f} ; {hi:+.4f}] saisons {ws}/8  (ref duel4h : 0,4148 vs 0,4182 = -0,0034)')
