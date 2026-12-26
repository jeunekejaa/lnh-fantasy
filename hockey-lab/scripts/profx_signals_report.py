import numpy as np, pandas as pd
R = pd.read_pickle('/home/claude/lab/profx_signals.pkl')
XS = ['X0', 'XC', 'X1', 'X2', 'X3', 'X4']
for X in XS: R['e_' + X] = (R[X] - R.r_fp).abs() * R.m          # erreur en FP totaux du reste de la saison
mae = lambda d, X: d['e_' + X].mean()
rmse = lambda d, X: np.sqrt((d['e_' + X] ** 2).mean())
hdr = f'{"":14s}' + ''.join(f'{X:>9s}' for X in XS)
print('=== Erreur moyenne sur les FP totaux du reste de la saison ===\n' + hdr)
for n in sorted(R.n.unique()): d = R[R.n == n]; print(f'{n:3d} matchs     ' + ''.join(f'{mae(d, X):9.2f}' for X in XS))
print(f'{"tous (MAE)":14s}' + ''.join(f'{mae(R, X):9.2f}' for X in XS))
print(f'{"tous (RMSE)":14s}' + ''.join(f'{rmse(R, X):9.2f}' for X in XS))
print('\n=== Par saison (MAE) ===\n' + hdr)
for s, d in R.groupby('season'): print(f'{s}-{(s + 1) % 100:02d}       ' + ''.join(f'{mae(d, X):9.2f}' for X in XS))
print('\nSaisons gagnées contre X0 / contre XC (sur 8) :')
for X in XS[1:]:
    w0 = sum(mae(d, X) < mae(d, 'X0') for _, d in R.groupby('season')); wc = sum(mae(d, X) < mae(d, 'XC') for _, d in R.groupby('season'))
    print(f'  {X} : {w0}/8 contre X0 · {wc}/8 contre XC')
jump = R.toi_n - R.toi_ly
print('\n=== Sous-groupes (MAE) ===\n' + f'{"":34s}' + ''.join(f'{X:>8s}' for X in XS))
for lab, m in [('promus (+2 min ou plus)', jump >= 2), ('rétrogradés (−2 min ou plus)', jump <= -2), ('rôle stable (±1 min)', jump.abs() <= 1),
               ('pas de saison l\'an passé', R.toi_ly.isna()), ('attaquants', R.grp == 'F'), ('défenseurs', R.grp == 'D'),
               ('tirs/60 en hausse (+2)', R.d_s60 >= 2), ('tirs/60 en baisse (−2)', R.d_s60 <= -2), ('saisons avec tentatives (2022+)', R.season >= 2022),
               ('top base (≥ 3 FP/m)', R.base_fp >= 3)]:
    x = R[m]; print(f'  {lab:32s}' + ''.join(f'{mae(x, X):8.2f}' for X in XS) + f'   n={len(x)}')
rng = np.random.default_rng(0); pids = R.pid.unique(); byp = {p: g.index.values for p, g in R.groupby('pid')}
seas = R.season.unique(); bys = {s: g.index.values for s, g in R.groupby('season')}
E = {X: R['e_' + X].values for X in XS}
def boot(by, keys, A, B):
    dd = []
    for _ in range(1000):
        ii = np.concatenate([by[k] for k in rng.choice(keys, len(keys))]); dd.append(E[A][ii].mean() - E[B][ii].mean())
    dd = np.array(dd); return f'{E[A].mean() - E[B].mean():+.2f} FP [{np.percentile(dd, 2.5):+.2f} ; {np.percentile(dd, 97.5):+.2f}] · P(meilleur) {(dd < 0).mean():.3f}'
print('\n=== Rééchantillonnage (1000) : écart d\'erreur moyenne, IC 95 % ===')
for A, B in [('XC', 'X0'), ('X1', 'XC'), ('X2', 'XC'), ('X3', 'XC'), ('X4', 'XC'), ('X4', 'X0')]:
    print(f'  {A} − {B}  par joueur : {boot(byp, pids, A, B)}')
    print(f'  {A} − {B}  par saison : {boot(bys, seas, A, B)}')
