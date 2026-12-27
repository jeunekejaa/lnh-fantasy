import sys, numpy as np, pandas as pd
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
var = sys.argv[1] if len(sys.argv) > 1 else 'base'
S = range(2016, 2026)
E = pd.concat([pd.read_pickle(f'/home/claude/lab/eq_vs_tree/{s}.pkl') for s in S])
H = pd.concat([pd.read_pickle(f'/home/claude/lab/honest_v71ps_parts/{s}.pkl') for s in S])[['season', 'pid'] + ['ps_' + c for c in ST] + ['v7c']]
P = pd.concat([pd.read_pickle(f'/home/claude/lab/eq_short/indices/{var}/{s}.pkl') for s in S])[['season', 'pid'] + ['pred_' + c for c in ST]]
R = E.merge(H, on=['season', 'pid']).merge(P, on=['season', 'pid']); R = R[R.gp >= 20].copy()
R['y'] = sum(SC[c] * R['y_' + c] for c in ST)
for k, p in dict(croise='int_', arbres='ps_', marcel='mar_', court='pred_').items(): R[k] = sum(SC[c] * R[p + c] for c in ST)
R['v71'] = R.v7c; R['mix_ref'] = (R.v71 + R.croise) / 2; R['mix_court'] = (R.v71 + R.court) / 2
R['mix3'] = (R.v71 + R.croise + R.court) / 3
M = ['marcel', 'croise', 'v71', 'mix_ref', 'court', 'mix_court', 'mix3']
mae = lambda d, m: np.average(np.abs(d.y - d[m]), weights=d.gp)
bias = lambda d, m: np.average(d[m] - d.y, weights=d.gp)
print('MAE FP/match', {m: round(mae(R, m), 4) for m in M})
rng = np.random.default_rng(0)
def ci(a, b, B=300):
    ea = (R.gp * (R[a] - R.y).abs()).groupby(R.pid).sum(); eb = (R.gp * (R[b] - R.y).abs()).groupby(R.pid).sum(); w = R.gp.groupby(R.pid).sum()
    v = []
    for _ in range(B):
        i = rng.choice(len(w), len(w)); v.append((ea.values[i].sum() - eb.values[i].sum()) / w.values[i].sum())
    return np.round(np.percentile(v, [2.5, 97.5]), 4)
win = lambda a, b: sum(mae(d, a) < mae(d, b) for _, d in R.groupby('season'))
for a, b in [('court', 'croise'), ('court', 'mix_ref'), ('mix_court', 'mix_ref'), ('mix_court', 'v71'), ('mix3', 'mix_ref')]:
    print(f'{a} - {b}: {mae(R,a)-mae(R,b):+.4f} IC95 {ci(a,b)} saisons gagnées {win(a,b)}/10')
print('par saison', {s: (round(mae(d, 'court'), 3), round(mae(d, 'croise'), 3)) for s, d in R.groupby('season')})
print('PAR STAT', {c: (round(np.average(np.abs(R['y_' + c] - R['pred_' + c]), weights=R.gp), 4), round(np.average(np.abs(R['y_' + c] - R['int_' + c]), weights=R.gp), 4)) for c in ST})
for lab, msk in [('vedettes base>=3.5', R.base >= 3.5), ('réel>=4', R.y >= 4)]:
    d = R[msk]; print(lab, len(d), 'MAE', {m: round(mae(d, m), 3) for m in M}); print('   biais', {m: round(bias(d, m), 3) for m in M})
print('max prédit', {m: round(R[m].max(), 2) for m in M}, 'réel', round(R.y.max(), 2))
R.to_pickle(f'/home/claude/lab/eq_short/indices/{var}/eval.pkl')
