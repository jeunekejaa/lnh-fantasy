import pickle, numpy as np, pandas as pd
R = pd.concat([pd.DataFrame(pickle.load(open(f'/home/claude/lab/tx/wk_{b}.pkl', 'rb'))) for b in (1.5, 2.0, 3.0)])
LAB = {1.5: 'C0 réaliste', 2.0: 'C1 forte', 3.0: 'C2 très forte'}; REF = 'X:0.15:20:0:3'; KS = [20, 16.7, 15, 13.3]
for b, d in R.groupby('beta'):
    P = d.pivot_table(index=['season', 'slot'], columns='strat', values='fp'); A = d.pivot_table(index=['season', 'slot'], columns='strat', values='adds')
    print(f'\n=== {LAB[b]} ===')
    print(f'{"K":>6s}{"gain vs W-1":>13s}{"écart vs K=20":>15s}{"IC 95 % (saisons)":>21s}{"saisons +":>11s}{"ajouts moy.":>13s}{"médiane":>9s}{"max":>6s}{"surplus max":>13s}')
    for k in KS:
        c = f'X:0.15:{k}:0:3'; g = P[c] - P['W-1']; e = (P[c] - P[REF]).groupby(level=0).mean()
        rng = np.random.default_rng(0); bs = [rng.choice(e.values, len(e)).mean() for _ in range(5000)]
        ex = (A[c] - A[REF])
        print(f'{k:6.1f}{g.mean():+13.0f}{e.mean():+15.1f}{"[" + format(np.percentile(bs, 2.5), "+.1f") + " ; " + format(np.percentile(bs, 97.5), "+.1f") + "]":>21s}{int((e > 0).sum()):>8d}/10{A[c].mean():13.1f}{A[c].median():9.0f}{A[c].max():6.0f}{ex.max():+13.0f}')
    e = (P['X:0.15:16.7:0:3'] - P[REF]); print('  K=16,7 par position : ', ' · '.join(f'pos. {s + 1} {e[e.index.get_level_values(1) == s].mean():+.0f}' for s in (0, 5, 11)))
