import numpy as np, pandas as pd
exec(open('/home/claude/scripts/k_check.py').read().split("out = []; KL = {}")[0])
def fpmae(d, K): p = sum(SC[c] * pr(d, c, K[c]) for c in ST); return np.average((p - d.r_fp).abs(), weights=d.m)
out = []
for s in range(2018, 2026):
    tr = O[O.season < s]; te = O[O.season == s].copy()
    K = {c: learn(tr, c, 2) for c in ST}
    for _ in range(2):                                   # descente par coordonnées sur l'erreur en FP (comme le réglage final de l'app)
        for c in ('sog', 'hit', 'blk', 'a', 'ppp', 'g'):
            K[c] = min(KG, key=lambda k: fpmae(tr, {**K, c: k}))
    te['FPK'] = sum(SC[c] * pr(te, c, K[c]) for c in ST)
    Ka = {c: (APP.get(c) or learn(tr, c, 2)) for c in ST}; te['APP'] = sum(SC[c] * pr(te, c, Ka[c]) for c in ST)
    out.append(te); print(s, {c: K[c] for c in ('g', 'a', 'ppp', 'sog', 'hit', 'blk')}, flush=True)
R = pd.concat(out, ignore_index=True)
mae = lambda d, V: np.average((d[V] - d.r_fp).abs(), weights=d.m)
for n in sorted(R.n.unique()): d = R[R.n == n]; print(f'{n:3d} matchs · APP {mae(d, "APP"):.4f} · k réglés sur l\'erreur FP {mae(d, "FPK"):.4f}')
print('tous · APP', round(mae(R, 'APP'), 4), '· FPK', round(mae(R, 'FPK'), 4), '· saisons gagnées', int(R.groupby('season').apply(lambda d: mae(d, 'FPK') < mae(d, 'APP')).sum()), '/8')
