import glob, numpy as np, pandas as pd
R = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/convC_parts/*.pkl'))], ignore_index=True)
VS = ['C0', 'C1', 'C2', 'C3']; mae = lambda d, v: np.average((d[v] - d.fpg).abs(), weights=d.gp)
R['rec'] = R.gp1.isna() & R.gp2.isna()
R['lgname'] = R.lg1.map({v: k for k, v in __import__('json').load(open('/home/claude/lab/convC_cats.json')).items()}) if False else R.lg1
print('joueurs-saisons :', len(R), '· recrues (aucun match LNH les 2 saisons passées) :', int(R.rec.sum()))
print(f'\n{"":28s}' + ''.join(f'{v:>9s}' for v in VS))
for lab, d in [('tous', R), ('recrues', R[R.rec]), ('non-recrues', R[~R.rec]), ('recrues ≤ 21 ans', R[R.rec & (R.age <= 21)]), ('recrues ≥ 22 ans', R[R.rec & (R.age >= 22)])]:
    print(f'{lab:28s}' + ''.join(f'{mae(d, v):9.4f}' for v in VS) + f'   n={len(d)} · biais C0 {np.average(d.C0 - d.fpg, weights=d.gp):+.3f}')
for v in VS[1:]:
    a = R.groupby('season').apply(lambda d: mae(d, v) < mae(d, 'C0')).sum(); b = R[R.rec].groupby('season').apply(lambda d: mae(d, v) < mae(d, 'C0')).sum()
    print(f'{v} bat C0 : tous {a}/10 saisons · recrues {b}/10')
rng = np.random.default_rng(0); x = R[R.rec]; ss = x.season.unique()
for v in VS[1:]:
    by = x.groupby('season').apply(lambda d: mae(d, v) - mae(d, 'C0')); bb = np.array([by.values[rng.integers(0, len(by), len(by))].mean() for _ in range(5000)])
    print(f'  recrues, {v} − C0 par saison : {by.mean():+.4f} · IC95 {np.percentile(bb, [2.5, 97.5]).round(4)} · P(meilleur) {(bb < 0).mean():.2f}')
