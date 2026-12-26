import json, collections, pandas as pd, numpy as np
C = json.load(open('/home/claude/lab/careers.json'))
rows = []
for p, v in C.items():
    for s, lg, gt, gp, g, a in v['st']: rows.append((int(p), int(str(s)[:4]), lg, gp, g, a))
R = pd.DataFrame(rows, columns=['pid', 'y', 'lg', 'gp', 'g', 'a']).groupby(['pid', 'y', 'lg'], as_index=False).sum()
R.to_pickle('/home/claude/lab/career_rows.pkl')
nhl = R[R['lg'] == 'NHL'].set_index(['pid', 'y'])
x = R[(R['lg'] != 'NHL') & (R['gp'] >= 15)].copy(); x['nxt'] = list(zip(x['pid'], x['y'] + 1))
x = x[[k in nhl.index for k in x['nxt']]].copy()
x['n_gp'] = [nhl.loc[k, 'gp'] for k in x['nxt']]; x['n_pts'] = [nhl.loc[k, 'g'] + nhl.loc[k, 'a'] for k in x['nxt']]; x['n_g'] = [nhl.loc[k, 'g'] for k in x['nxt']]
x = x[x['n_gp'] >= 20]
f = x.groupby('lg').apply(lambda d: pd.Series({'n': len(d), 'pts': (d['n_pts'] / d['n_gp']).sum() / ((d['g'] + d['a']) / d['gp']).sum(), 'g': (d['n_g'] / d['n_gp']).sum() / (d['g'] / d['gp']).clip(lower=0.01).sum()}))
print(f[f['n'] >= 25].sort_values('n', ascending=False).round(3).to_string())
