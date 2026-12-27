import sys, pandas as pd, numpy as np
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4)
tag = sys.argv[1]; seasons = [int(a) for a in sys.argv[2:]]
for s in seasons:
    A = pd.read_pickle(f'/home/claude/lab/honest_v71ps_parts/{s}.pkl'); B = pd.read_pickle(f'/home/claude/lab/audit_v71_{tag}/honest_v71ps_parts/{s}.pkl')
    J = A.merge(B, on=['season', 'pid'], suffixes=('', '_b'))
    m = J[J.gp >= 20]
    mae = lambda c: round(np.average((m[c] - m.fpg).abs(), weights=m.gp), 4) if len(m) else None
    print(s, tag, 'n', len(J), '|dv7c| moyen', round((J.v7c - J.v7c_b).abs().mean(), 4), 'MAE v7c prod/var', mae('v7c'), mae('v7c_b'))
    c = J[J.pid == 8481540]
    if len(c): c = c.iloc[0]; print('  Caufield', tag, {k: round(float(c[k + '_b']), 4) for k in ['v7c', 'v6c', 'ps_g', 'ps_a', 'ps_ppp', 'ps_sog', 'ps_hit', 'ps_blk']}, 'somme', round(sum(SC[k] * c['ps_' + k + '_b'] for k in SC), 4))
