import glob, pickle, numpy as np, pandas as pd, sys
R = pd.DataFrame([r for f in glob.glob('/home/claude/lab/tx/wsim_*.pkl') for r in pickle.load(open(f, 'rb'))])
LAB = {1.5: 'C0 réaliste', 2.0: 'C1 forte', 3.0: 'C2 très forte'}
rng = np.random.default_rng(0)
for b, d in R.groupby('beta'):
    P = d.pivot_table(index=['season', 'slot'], columns='strat', values='fp'); base = P['W-1']
    print(f'\n=== {LAB[b]} (β = {b}) · {len(P)} saisons-équipes ===')
    print(f'{"":8s}{"FP total":>10s}{"gain vs W-1":>13s}{"IC 95 % saisons":>20s}{"ajouts":>8s}{"rentables":>10s}{"ajouts/rentable":>16s}{"FP perdus":>11s}{"délai méd.":>11s}')
    for s_ in ['W-1', 'W0', 'W1', 'W2', 'OR']:
        g = P[s_] - base; ss = g.index.get_level_values(0).unique()
        bs = [g[g.index.get_level_values(0).isin(rng.choice(ss, len(ss)))].mean() for _ in range(1000)] if s_ != 'W-1' else [0, 0]
        x = d[d.strat == s_]
        print(f'{s_:8s}{P[s_].mean():10.0f}{g.mean():+13.0f}{"[" + format(np.percentile(bs, 2.5), "+.0f") + " ; " + format(np.percentile(bs, 97.5), "+.0f") + "]":>20s}{x.adds.mean():8.1f}{x.good.mean():10.1f}{(x.adds.sum() / max(x.good.sum(), 1)):16.1f}{x.lost.mean():11.0f}{x.delay.median():11.1f}')
    for a, c in [('W2', 'W0'), ('W2', 'W1'), ('W1', 'W-1')]:
        g = P[a] - P[c]; ss = g.index.get_level_values(0).unique()
        bs = [g[g.index.get_level_values(0).isin(rng.choice(ss, len(ss)))].mean() for _ in range(1000)]
        print(f'  {a} − {c} : {g.mean():+.1f} FP [IC {np.percentile(bs, 2.5):+.1f} ; {np.percentile(bs, 97.5):+.1f}] · saisons-équipes où {a} gagne {int((g > 0).sum())}/{len(g)}, égalité {int((g == 0).sum())}')
    print(f'  part du plafond (oracle) récupérée par W0 : {(P.W0 - base).mean() / (P.OR - base).mean():.0%}')
