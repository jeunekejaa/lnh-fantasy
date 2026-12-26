import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score as auc, average_precision_score as ap
from scipy.stats import spearmanr
R = pd.read_pickle('/home/claude/lab/modelB.pkl'); sk = pd.read_pickle('/home/claude/lab/sk.pkl')
tot = sk.groupby(['season', 'pid']).fp.sum().reset_index()
TH = {s: d.fp.nlargest(228).min() for s, d in tot.groupby('season')}     # FP du 228e patineur : environ le dernier patineur repêché dans ta ligue
R['th'] = (R.year + 1).map(TH); R['rel'] = (R.fp_next >= R.th).astype(int)
nm = sk.groupby('pid').name.first()
print(f'observations jugées : {len(R)} · cohortes {R.year.min()}-{R.year.max()} (saisons cibles {R.year.min()+1}-{R.year.max()+1})')
print('seuil « repêchable » (FP du 228e patineur) :', {s + 1: round(TH[s + 1]) for s in sorted(R.year.unique())})
print(f'recrues qui ont dépassé le seuil (parmi les espoirs observés) : {R.rel.sum()} sur {R.year.nunique()} saisons, soit {R.rel.sum() / R.year.nunique():.1f} par saison')
print(f'\n{"":4s}{"erreur FP":>10s}{"Spearman":>9s}{"AUC repêch.":>12s}{"AUC-PR":>8s}' + ''.join(f'{"trouvées top" + str(k):>15s}' for k in (10, 20, 40)) + f'{"FP réels top 10":>16s}')
for m in ('B0', 'B1', 'B2'):
    rec = {k: np.mean([d.nlargest(k, m).rel.sum() / max(d.rel.sum(), 1) for _, d in R.groupby('year')]) for k in (10, 20, 40)}
    t10 = R.groupby('year').apply(lambda d: d.nlargest(10, m).fp_next.mean()).mean()
    print(f'{m:4s}{(R[m] - R.fp_next).abs().mean():10.2f}{spearmanr(R[m], R.fp_next).statistic:9.3f}{auc(R.rel, R[m]):12.3f}{ap(R.rel, R[m]):8.3f}' + ''.join(f'{rec[k]:15.0%}' for k in (10, 20, 40)) + f'{t10:16.1f}')
print(f'\nP(1+ match LNH) : AUC {auc(R.play, R.p_play):.3f} · annoncé {R.p_play.mean():.3f} vs réel {R.play.mean():.3f}')
print(f'P(40+ matchs)    : AUC {auc(R.g40, R.p_g40):.3f} · annoncé {R.p_g40.mean():.3f} vs réel {R.g40.mean():.3f}')
print('\nCalibration B2 (FP annoncés vs réels) :')
b = pd.cut(R.B2, [-1, 1, 5, 20, 50, 100, 150, 1000]); print(R.groupby(b, observed=True).agg(n=('fp_next', 'size'), annonce=('B2', 'mean'), reel=('fp_next', 'mean'), seuil_atteint=('rel', 'mean')).round(2).to_string())
rng = np.random.default_rng(0); ys = R.year.unique(); by = {y: R[R.year == y] for y in ys}
for A_, B_ in [('B1', 'B0'), ('B2', 'B1')]:
    dd = [(lambda x: ap(x.rel, x[A_]) - ap(x.rel, x[B_]))(pd.concat([by[y] for y in rng.choice(ys, len(ys))])) for _ in range(1000)]
    print(f'{A_} − {B_} : AUC-PR {np.mean(dd):+.3f} [{np.percentile(dd, 2.5):+.3f} ; {np.percentile(dd, 97.5):+.3f}] · cohortes gagnées {sum(ap(d.rel, d[A_]) > ap(d.rel, d[B_]) for d in by.values() if d.rel.sum())}/{sum(1 for d in by.values() if d.rel.sum())}')
print('\nTop 6 prévus par B2 chaque été (FP prévus → réels ; ✓ = au-dessus du seuil) :')
for y, d in R.groupby('year'):
    x = d.nlargest(6, 'B2'); print(f'  été {y + 1} : ' + ' · '.join(f'{nm.get(int(p), "?") if pd.notna(p) else "?"} ({l}) {b:.0f}→{f:.0f}{"✓" if r else ""}' for p, l, b, f, r in zip(x.pid, x.lg, x.B2, x.fp_next, x.rel)))
# les recrues rentables que B2 a ratées (pas dans son top 40)
miss = pd.concat([d[(d.rel == 1) & (d.B2.rank(ascending=False) > 40)] for _, d in R.groupby('year')])
print(f'\nRecrues rentables hors du top 40 de B2 : {len(miss)}/{R.rel.sum()} — par ligue :', miss.lg.value_counts().to_dict())
print('  exemples :', ', '.join(f'{nm.get(int(p), "?")} {y+1} ({l}, {f:.0f} FP)' for p, y, l, f in zip(miss.pid, miss.year, miss.lg, miss.fp_next) if pd.notna(p))[:600])
