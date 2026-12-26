import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score
R = pd.read_pickle('/home/claude/lab/modelA.pkl'); MS = ['A0', 'A1', 'A2', 'A3', 'A3a']
def met(d, m, T):
    p, y = d[f'{m}_{T}'], d[T]; ok = p.notna(); p, y = p[ok], y[ok]
    return roc_auc_score(y, p) if y.nunique() > 1 else np.nan, average_precision_score(y, p), ((p - y) ** 2).mean()
def recall(d, m, T, k):
    r = [g.nlargest(k, f'{m}_{T}')[T].sum() / max(g[T].sum(), 1) for _, g in d.groupby('year') if g[T].sum() > 0]; return np.mean(r)
print(f'observations jugées : {len(R)} (cohortes 2008-2020) · taux R82 {R.R82.mean():.1%} · R164 {R.R164.mean():.1%} · R246 {R.R246.mean():.1%}')
print(f'joueurs par cohorte : {R.groupby("year").size().mean():.0f} en moyenne · réguliers (R164) par cohorte : {R.groupby("year").R164.sum().mean():.0f}')
for T in ('R164', 'R82', 'R246'):
    print(f'\n=== Cible {T} ({"principale" if T == "R164" else "robustesse"}) ===')
    print(f'{"":6s}{"AUC":>7s}{"AUC-PR":>8s}{"Brier":>8s}{"rappel@100":>11s}{"@200":>7s}{"@300":>7s}')
    for m in MS:
        a, ap, b = met(R, m, T); print(f'{m:6s}{a:7.3f}{ap:8.3f}{b:8.4f}' + ''.join(f'{recall(R, m, T, k):{w}.1%}' for k, w in ((100, 11), (200, 7), (300, 7))))
T = 'R164'
print('\n=== Calibration (A3, R164) : probabilité annoncée vs taux réel ===')
b = pd.cut(R[f'A3_{T}'], [0, .01, .03, .1, .2, .35, .5, .7, 1]); print(R.groupby(b, observed=True).agg(n=(T, 'size'), annonce=(f'A3_{T}', 'mean'), reel=(T, 'mean')).round(3).to_string())
print('\n=== Stabilité par période (A3, R164) ===')
for lab, d in [('2008-2012', R[R.year <= 2012]), ('2013-2016', R[R.year.between(2013, 2016)]), ('2017-2020', R[R.year >= 2017])]:
    a, ap, b_ = met(d, 'A3', T); a1, ap1, _ = met(d, 'A1', T); print(f'  {lab} : AUC {a1:.3f} → {a:.3f} · AUC-PR {ap1:.3f} → {ap:.3f} (A1 → A3) · annoncé {d["A3_"+T].mean():.3f} vs réel {d[T].mean():.3f}')
print('\n=== Par ligue (A3, R164) ===')
for l, d in R.groupby('lg'):
    a, ap, _ = met(d, 'A3', T); a1, ap1, _ = met(d, 'A1', T); print(f'  {l:6s} n={len(d):5d} réguliers {d[T].sum():4d} · AUC {a1:.3f} → {a:.3f} · AUC-PR {ap1:.3f} → {ap:.3f}')
print('\n=== Repêchés connus vs non repêchés (A3, R164) ===')
for lab, d in [('repêchés (rang connu)', R[R.drafted_known == 1]), ('non repêchés à ce moment', R[R.drafted_known == 0])]:
    a, ap, _ = met(d, 'A3', T); a1, ap1, _ = met(d, 'A1', T); print(f'  {lab:26s} n={len(d):5d} réguliers {d[T].sum():4d} ({d[T].mean():.1%}) · AUC A1 {a1:.3f} → A3 {a:.3f} · AUC-PR {ap1:.3f} → {ap:.3f}')
d = R[R.drafted_known == 1]; a, ap, b_ = met(d, 'A3d', T); a3, ap3, b3 = met(d, 'A3', T)
print(f'  sur les repêchés : appris sur les repêchés seulement AUC {a:.3f} AUC-PR {ap:.3f} Brier {b_:.4f} · appris sur tout l\'univers AUC {a3:.3f} AUC-PR {ap3:.3f} Brier {b3:.4f}')
rng = np.random.default_rng(0); ys = R.year.unique(); by = {y: R[R.year == y] for y in ys}
print('\n=== Rééchantillonnage par cohorte (1000), IC 95 % ===')
for A_, B_ in [('A1', 'A0'), ('A2', 'A1'), ('A3', 'A2'), ('A3a', 'A3')]:
    dd = []
    for _ in range(1000):
        x = pd.concat([by[y] for y in rng.choice(ys, len(ys))]); dd.append((average_precision_score(x[T], x[f'{A_}_{T}']) - average_precision_score(x[T], x[f'{B_}_{T}']), ((x[f'{A_}_{T}'] - x[T]) ** 2).mean() - ((x[f'{B_}_{T}'] - x[T]) ** 2).mean()))
    dd = np.array(dd); print(f'  {A_} − {B_} : AUC-PR {np.mean(dd[:,0]):+.3f} [{np.percentile(dd[:,0],2.5):+.3f} ; {np.percentile(dd[:,0],97.5):+.3f}] · Brier {np.mean(dd[:,1]):+.4f} [{np.percentile(dd[:,1],2.5):+.4f} ; {np.percentile(dd[:,1],97.5):+.4f}]')
import pickle
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); nm = sk.groupby('pid').name.first()
print('\n=== Exemples : non repêchés (à ce moment) les mieux classés par A3, cohortes 2014-2018 ===')
x = R[(R.drafted_known == 0) & R.year.between(2014, 2018)].nlargest(12, 'A3_R164')
x['nom'] = [nm.get(int(p), '—') if pd.notna(p) else '(jamais LNH) ' + str(k).split('|')[0] for p, k in zip(x.pid, x.person)]
print(x[['year', 'nom', 'lg', 'age', 'ppg', 'A3_R164', 'nhl_next5', 'R164']].round(2).to_string(index=False))
