import glob, pickle, numpy as np, pandas as pd
R = pd.DataFrame([r for f in glob.glob('/home/claude/lab/tx/wqf_1.5_*.pkl') for r in pickle.load(open(f, 'rb'))])
P = R.pivot_table(index=['season', 'slot'], columns='strat', values='fp'); A = R.pivot_table(index=['season', 'slot'], columns='strat', values='adds')
LAB = {'P:0.15:20:0:3': 'W0P (app, onglet Joueurs disponibles)', 'Q:best:0': '« Que faire ? » Meilleurs moves', 'Q:court:0': '« Que faire ? » Gagner cette semaine',
       'Q:long:0': '« Que faire ? » Long terme', 'Q:best:1': 'Meilleurs moves + filtre W0', 'Q:court:1': 'Gagner cette semaine + filtre W0', 'Q:long:1': 'Long terme + filtre W0'}
def ci(g):
    g = g.groupby(level=0).mean(); rng = np.random.default_rng(0); b = [rng.choice(g.values, len(g)).mean() for _ in range(5000)]
    return g.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5), int((g > 0).sum())
print(f'{len(P)} saisons-équipes · concurrence C0 · alignement quotidien 10 A + 6 D + 2 UTIL\n')
print(f'{"":42s}{"gain vs aucun ajout":>22s}{"IC 95 %":>16s}{"saisons +":>10s}{"ajouts/saison":>15s}{"max":>6s}{"vs W0P":>10s}')
for k, n in LAB.items():
    m, lo, hi, w = ci(P[k] - P['W-1']); d = (P[k] - P['P:0.15:20:0:3']).mean()
    print(f'{n:42s}{m:+22.0f}{"[" + format(lo, "+.0f") + " ; " + format(hi, "+.0f") + "]":>16s}{w:>7d}/10{A[k].mean():15.0f}{A[k].max():6.0f}{d:+10.0f}')
print('\nFP par ajout (gain ÷ ajouts) :', ' · '.join(f'{LAB[k].split("» ")[-1] if "»" in LAB[k] else LAB[k][:4]} {(P[k] - P["W-1"]).mean() / max(A[k].mean(), .1):.1f}' for k in LAB))
for a, b in [('Q:best:1', 'Q:best:0'), ('Q:court:1', 'Q:court:0'), ('Q:long:1', 'Q:long:0'), ('Q:court:0', 'P:0.15:20:0:3')]:
    m, lo, hi, w = ci(P[a] - P[b]); print(f'  {LAB[a]} − {LAB[b]} : {m:+.0f} [{lo:+.0f} ; {hi:+.0f}] · saisons + {w}/10')
