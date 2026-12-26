import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score as auc, average_precision_score as ap, log_loss
R = pd.read_pickle('/home/claude/lab/modelA2.pkl'); C = R[R.year.between(2013, 2020)].reset_index(drop=True)
BINS = [0, .01, .03, .1, .2, .35, .5, .7, 1.0001]
def ece(p, y): b = pd.cut(p, BINS, include_lowest=True); g = pd.DataFrame({'p': p, 'y': y, 'b': b}).groupby('b', observed=True); return (g.size() * (g.p.mean() - g.y.mean()).abs()).sum() / len(p)
def top(p, y): m = p >= .5; return f'{p[m].mean():.2f}→{y[m].mean():.2f} (n={m.sum()})'
V = [(M, c) for M in ('G', 'RNR') for c in ('', '_platt', '_iso', '_pop')]
for T in ('R164', 'R164n'):
    print(f'\n=== {T} · cohortes 2013-2020 (calibrées hors échantillon) · n={len(C)} · taux {C[T].mean():.1%} ===')
    print(f'{"":14s}{"AUC":>7s}{"AUC-PR":>8s}{"Brier":>8s}{"logloss":>9s}{"ECE":>8s}   annoncé≥50 % → réel')
    for M, c in V:
        p, y = C[f'{M}_{T}{c}'].values, C[T].values
        print(f'{M + (c or " brut"):14s}{auc(y, p):7.3f}{ap(y, p):8.3f}{((p - y) ** 2).mean():8.4f}{log_loss(y, np.clip(p, 1e-4, 1 - 1e-4)):9.4f}{ece(p, y):8.4f}   {top(p, y)}')
    for lab, d in [('repêchés', C[C.drafted_known == 1]), ('non repêchés', C[C.drafted_known == 0])]:
        print(f'  {lab:12s} n={len(d):5d} taux {d[T].mean():.1%} · ' + ' · '.join(f'{M}{c or " brut"}: AUC-PR {ap(d[T], d[f"{M}_{T}{c}"]):.3f} Brier {((d[f"{M}_{T}{c}"] - d[T]) ** 2).mean():.4f}' for M, c in [('G', ''), ('RNR', ''), ('RNR', '_iso'), ('RNR', '_pop')]))
T = 'R164'; rng = np.random.default_rng(0)
print('\n=== Rééchantillonnage (1000), IC 95 % — R164 ===')
for by in ('person', 'year'):
    grp = {k: g.index.values for k, g in C.groupby(by)}; keys = list(grp)
    for A_, B_ in [('RNR_R164', 'G_R164'), ('G_R164_iso', 'G_R164'), ('RNR_R164_iso', 'RNR_R164'), ('RNR_R164_pop', 'RNR_R164'), ('RNR_R164_iso', 'G_R164')]:
        da, db = [], []
        for _ in range(1000):
            ii = np.concatenate([grp[keys[i]] for i in rng.choice(len(keys), len(keys))]); x = C.loc[ii]
            da.append(((x[A_] - x[T]) ** 2).mean() - ((x[B_] - x[T]) ** 2).mean()); db.append(ap(x[T], x[A_]) - ap(x[T], x[B_]))
        print(f'  par {"joueur" if by == "person" else "cohorte":7s} {A_:13s} − {B_:13s} : Brier {np.mean(da):+.4f} [{np.percentile(da, 2.5):+.4f} ; {np.percentile(da, 97.5):+.4f}] · AUC-PR {np.mean(db):+.3f} [{np.percentile(db, 2.5):+.3f} ; {np.percentile(db, 97.5):+.3f}]')
print('\nCohortes où RNR bat G (Brier, R164) :', sum(((d.RNR_R164 - d.R164) ** 2).mean() < ((d.G_R164 - d.R164) ** 2).mean() for _, d in C.groupby('year')), '/ 8')
print('\n=== Diagnostic lock-out / COVID (modèle G brut, toutes cohortes 2008-2020) : annoncé vs réel ===')
for lab, d in [('2008-2011 (fenêtre avec lock-out 2012-13)', R[R.year <= 2011]), ('2012-2013 (fenêtres normales)', R[R.year.between(2012, 2013)]),
               ('2014-2019 (fenêtre avec COVID)', R[R.year.between(2014, 2019)]), ('2020 (après COVID)', R[R.year == 2020])]:
    print(f'  {lab:42s} R164 : {d.G_R164.mean():.3f} vs {d.R164.mean():.3f} · R164n : {d.G_R164n.mean():.3f} vs {d.R164n.mean():.3f} · AUC {auc(d.R164, d.G_R164):.3f} / {auc(d.R164n, d.G_R164n):.3f}')
for y, d in R.groupby('year'): print(f'    {y} : R164 annoncé {d.G_R164.mean():.3f} réel {d.R164.mean():.3f} · R164n annoncé {d.G_R164n.mean():.3f} réel {d.R164n.mean():.3f} · matchs disponibles {d.avail5.iloc[0]}')
