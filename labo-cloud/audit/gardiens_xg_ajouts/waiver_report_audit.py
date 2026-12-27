"""Bilan du test principal de la règle d'ajout (audit). Usage : waiver_report_audit.py <dossier des wmain_*.pkl>"""
import glob, pickle, sys, numpy as np, pandas as pd
D = sys.argv[1]; R = pd.DataFrame([r for f in sorted(glob.glob(D + '/wmain_*.pkl')) for r in pickle.load(open(f, 'rb'))])
P = R.pivot_table(index=['season', 'slot'], columns='strat', values='fp'); rng = np.random.default_rng(0)
N = {'W-1': 'aucun ajout', 'P:0.15:20:0:3': 'W0P', 'Q:court:0': '« Que faire ? » court', 'Q:court15:0': 'court + constante 1,5'}
print(f'{len(P)} saisons-équipes ({P.index.get_level_values(0).min()}-{P.index.get_level_values(0).max()}, 3 rangs de repêchage), β = {R.beta.iloc[0]}')
for s in N: x = R[R.strat == s]; print(f'  {N[s]:24s} FP {P[s].mean():7.0f} · vs aucun {P[s].mean() - P["W-1"].mean():+5.0f} · ajouts/saison {x.adds.mean():5.1f} · rentables {x.good.mean():5.1f}')
def cmp(a, b):
    g = (P[a] - P[b]).groupby(level=0).mean(); bs = [g.loc[rng.choice(g.index, len(g))].mean() for _ in range(2000)]
    print(f'  {N[a]} − {N[b]} : {g.mean():+.0f} FP/saison [IC {np.percentile(bs, 2.5):+.0f} ; {np.percentile(bs, 97.5):+.0f}] · saisons gagnées {int((g > 0).sum())}/{len(g)}')
cmp('Q:court15:0', 'P:0.15:20:0:3'); cmp('Q:court15:0', 'Q:court:0'); cmp('Q:court:0', 'P:0.15:20:0:3')
