import numpy as np, pandas as pd
R = pd.read_pickle('/home/claude/lab/profx_xg_app.pkl')
XS = ['X0', 'XC', 'X1', 'XGi', 'XGo', 'XG', 'X1G']
for X in XS + ['h' + x for x in XS[1:]]: R['e_' + X] = (R[X] - R.r_fp).abs() * R.m
mae = lambda d, X: d['e_' + X].mean()
hdr = f'{"":16s}' + ''.join(f'{X:>8s}' for X in XS)
print('=== MAE FP totaux du reste de la saison (ridge) ===\n' + hdr)
for n, d in R.groupby('n'): print(f'{n:3d} matchs       ' + ''.join(f'{mae(d, X):8.2f}' for X in XS))
print(f'{"tous":16s}' + ''.join(f'{mae(R, X):8.2f}' for X in XS))
print(f'{"tous RMSE":16s}' + ''.join(f'{np.sqrt((R["e_"+X]**2).mean()):8.2f}' for X in XS))
print(f'{"arbres (tous)":16s}{"":8s}' + ''.join(f'{mae(R, "h"+X):8.2f}' for X in XS[1:]))
print('\n=== Par saison ===\n' + hdr)
for s, d in R.groupby('season'): print(f'{s}-{(s+1)%100:02d}         ' + ''.join(f'{mae(d, X):8.2f}' for X in XS))
print('\nSaisons gagnées :')
for A, B in [('XGi', 'XC'), ('XGo', 'XC'), ('XG', 'XC'), ('X1G', 'X1'), ('X1G', 'X0')]:
    print(f'  {A} contre {B} : {sum(mae(d, A) < mae(d, B) for _, d in R.groupby("season"))}/8')
print('\n=== Sous-groupes ===\n' + f'{"":34s}' + ''.join(f'{X:>8s}' for X in XS))
q = lambda c, p: R[c].quantile(p)
for lab, m in [('chanceux au tir (fin ≥ 90e cent.)', R.fin >= q('fin', .9)), ('malchanceux au tir (≤ 10e)', R.fin <= q('fin', .1)),
               ('chance sur la glace (≥ 90e)', R.oluck >= q('oluck', .9)), ('malchance sur la glace (≤ 10e)', R.oluck <= q('oluck', .1)),
               ('top base (≥ 3 FP/m)', R.base_fp >= 3), ('attaquants', R.grp == 'F'), ('défenseurs', R.grp == 'D'), ('pas de saison l\'an passé', R.toi_ly.isna())]:
    x = R[m]; print(f'  {lab:32s}' + ''.join(f'{mae(x, X):8.2f}' for X in XS) + f'   n={len(x)}')
rng = np.random.default_rng(0)
print('\n=== Rééchantillonnage (1000), IC 95 % ===')
for by in ['pid', 'season']:
    grp = {k: g.index.values for k, g in R.groupby(by)}; keys = list(grp)
    for A, B in [('XGi', 'XC'), ('XGo', 'XC'), ('XG', 'XC'), ('X1G', 'X1'), ('X1G', 'X0')]:
        ea, eb = R['e_' + A].values, R['e_' + B].values; dd = []
        for _ in range(1000):
            ii = np.concatenate([grp[keys[i]] for i in rng.choice(len(keys), len(keys))]); dd.append(ea[ii].mean() - eb[ii].mean())
        print(f'  {by:6s} {A} − {B} : {ea.mean() - eb.mean():+.2f} [{np.percentile(dd, 2.5):+.2f} ; {np.percentile(dd, 97.5):+.2f}]')
