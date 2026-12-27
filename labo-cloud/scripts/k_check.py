"""k de l'app contre k du labo, toutes choses égales (même base, même correction de rôle), validation chronologique stricte 2018-19 à 2025-26.
APP  : k actuels de l'app (tirs 5, MEÉ 12, TB 50, passes 50, PPP 50).
LAB2 : k appris sur les saisons passées, erreur quadratique.   LAB1 : idem, erreur absolue (comme le backtest de l'app).
GEO  : moyenne géométrique APP × LAB2.   Buts et PDN : même k pour toutes les versions (appris sur les saisons passées)."""
import numpy as np, pandas as pd
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
O = pd.read_pickle('/home/claude/lab/profx_regime.pkl')        # situations 2018-2025 (déjà jugées) — on refait l'apprentissage ici
import glob
full = pd.read_pickle('/home/claude/lab/profx_regime.pkl')
APP = dict(a=50, ppp=50, sog=5, hit=12, blk=50)
KG = [2, 5, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150, 200]
# on a besoin des saisons 2016-2017 pour apprendre : reconstruire les situations complètes
exec(open('/home/claude/scripts/profx_regime.py').read().split("print('situations")[0])
pr = lambda d, c, k: (k * d['bb_' + c] + d['o_' + c]) / (k + d['n'])
def learn(tr, c, loss):
    f = (lambda e: np.average(e ** 2, weights=tr.m)) if loss == 2 else (lambda e: np.average(np.abs(e), weights=tr.m))
    return min(KG, key=lambda k: f(pr(tr, c, k) - tr['r_' + c]))
out = []; KL = {}
for s in range(2018, 2026):
    tr = O[O.season < s]; te = O[O.season == s].copy()
    for c in ST:
        k2, k1 = learn(tr, c, 2), learn(tr, c, 1); KL.setdefault(c, []).append((k2, k1))
        ka = APP.get(c, k2)
        for V, k in (('APP', ka), ('LAB2', k2), ('LAB1', k1), ('GEO', float(np.sqrt(ka * k2)))):
            te[f'{V}_{c}'] = pr(te, c, k)
    for V in ('APP', 'LAB2', 'LAB1', 'GEO'): te[V] = sum(SC[c] * te[f'{V}_{c}'] for c in ST)
    out.append(te)
R = pd.concat(out, ignore_index=True); VS = ['APP', 'LAB2', 'LAB1', 'GEO']
print('k appris (erreur quadratique / absolue), par saison jugée :')
for c in ('a', 'ppp', 'sog', 'hit', 'blk'): print(f'  {c:4s} app {APP[c]:3d} · labo {[x[0] for x in KL[c]]} / {[x[1] for x in KL[c]]}')
mae = lambda d, V: np.average((d[V] - d.r_fp).abs(), weights=d.m)
print('\n=== Erreur FP/match du reste de la saison ===')
print(f'{"":10s}' + ''.join(f'{V:>10s}' for V in VS))
for n in sorted(R.n.unique()): d = R[R.n == n]; print(f'{n:3d} matchs ' + ''.join(f'{mae(d, V):10.4f}' for V in VS))
print(f'{"tous":10s}' + ''.join(f'{mae(R, V):10.4f}' for V in VS))
print('\n=== Par stat (erreur absolue en FP, tous moments) ===')
for c in ('a', 'ppp', 'sog', 'hit', 'blk'):
    print(f'  {c:4s} ' + ' · '.join(f'{V} {np.average(SC[c] * (R[f"{V}_{c}"] - R["r_" + c]).abs(), weights=R.m):.5f}' for V in VS))
print('\nSaisons gagnées contre APP (sur 8) :', {V: int(R.groupby('season').apply(lambda d: mae(d, V) < mae(d, 'APP')).sum()) for V in VS[1:]})
rng = np.random.default_rng(0); byp = {p: g.index.values for p, g in R.groupby('pid')}; pids = np.array(list(byp)); W = R.m.values
E = {V: ((R[V] - R.r_fp).abs() * R.m).values for V in VS}
for V in VS[1:]:
    dd = []
    for _ in range(1000):
        ii = np.concatenate([byp[p] for p in rng.choice(pids, len(pids))]); dd.append((E[V][ii].sum() - E['APP'][ii].sum()) / W[ii].sum())
    dd = np.array(dd); print(f'  {V} − APP : {dd.mean():+.5f} [{np.percentile(dd, 2.5):+.5f} ; {np.percentile(dd, 97.5):+.5f}] · P(meilleur) {(dd < 0).mean():.3f}')
