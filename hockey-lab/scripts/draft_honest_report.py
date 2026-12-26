import numpy as np, pandas as pd
D = pd.read_pickle('/home/claude/lab/draft_honest.pkl'); P = pd.read_pickle('/home/claude/lab/draft_honest_picks.pkl')
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); nm = sk.groupby('pid').name.first()
rng = np.random.default_rng(1); ss = D.season.unique()
def cmp(a, b):
    bb = np.array([pd.concat([D[D.season == q] for q in rng.choice(ss, len(ss))]).pipe(lambda x: (x[a] - x[b]).mean()) for _ in range(2000)])
    return f'{D[a].mean() - D[b].mean():+7.1f} [IC {np.percentile(bb, 2.5):+.0f} ; {np.percentile(bb, 97.5):+.0f}] · mieux {int((D[a] > D[b]).sum())}/{len(D)} · saisons + {int(D.groupby("season").apply(lambda d: (d[a] - d[b]).mean() > 0).sum())}/10'
LAB = {'D0': 'ancien bassin (fuite), v7.1', 'D1': 'honnête, v7.1 seul', 'D2': 'honnête, espoirs par B2', 'D3': 'honnête, B2 × P(jouer)', 'D4': 'honnête, P(seuil) × FP'}
print(f'{len(D)} repêchages par stratégie · FP réels de l\'alignement (ballottage compris)\n')
for k, l in LAB.items(): print(f'  {k} {l:30s} {D[k].mean():6.0f} · espoirs sans passé LNH choisis {D["pros_" + k].mean():.2f} · patineurs à 0 match choisis {D["zero_" + k].mean():.2f}')
print('\nEffet de la fuite : D0 − D1 :', cmp('D0', 'D1'))
for k in ('D2', 'D3', 'D4'): print(f'{k} − D1 :', cmp(k, 'D1'))
print('\n=== Réévaluation de C1 (v7.1 contre v7 sans C1) ===')
print('  ancien bassin (fuite) : D0 − D0_v7 :', cmp('D0', 'D0_v7'))
print('  bassin honnête, v7.1 seul : D1 − D1_v7 :', cmp('D1', 'D1_v7'))
print('  bassin honnête, avec B2 : D2 − D2_v7 :', cmp('D2', 'D2_v7'))
print('\n=== Espoirs (moins de 82 matchs, présents dans B) choisis — tirage 1 ===')
for k, d in P.groupby('strat'):
    print(f'  {k} : {len(d)} choix · ronde moyenne {d.ronde.mean():.1f} · FP réels moyens {d.act.mean():.0f} · à 0 FP {(d.act == 0).mean():.0%}')
x = P[P.strat == 'D2'].groupby(['season', 'pid']).agg(n=('slot', 'size'), ronde=('ronde', 'mean'), act=('act', 'first')).reset_index().sort_values('n', ascending=False)
print('  D2, espoirs les plus souvent choisis :', ' · '.join(f'{nm.get(int(p), "?")} {s} (r{r:.0f}, {a:.0f} FP)' for s, p, r, a in zip(x.season, x.pid, x.ronde, x.act) if p == p)[:900])
