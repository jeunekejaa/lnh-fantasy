import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
d = pd.read_pickle('/home/claude/lab/base2.pkl')
x3 = pd.read_pickle('/home/claude/lab/idea3.pkl'); x8 = pd.read_pickle('/home/claude/lab/idea8.pkl')
d = d.merge(x3, on=['season', 'gameId', 'pid'], how='left').merge(x8, on=['season', 'gameId', 'pid'], how='left')
R = (((0.5 * d['r3'] + 0.5 * d['ss']) + 0.02) / (d['emb'] + 0.02)).fillna(1).clip(0.4, 2.5)
rt = d['rt'].fillna(1)
def mk(dd, th):
    a, b = th
    return (L.fp_of(dd) + 2.85 * dd['p_ppp'] * (R ** a - 1)) * rt ** b
g, full, tab = L.loso(d, mk, [(a, b) for a in (0, .75, 1, 1.25) for b in (0, .2, .3, .4)], 'idée 3 (rôle en AN) + temps de jeu des 3 derniers matchs')
print('   réglage (1, 0.3) :', ' '.join(f'{s%100:02d}:{v:+.4f}' for s, v in (L._cal_mse(L._agg(d, d['pfp'], d['season'].isin(L.TEST) & (d['n'] >= 5))) - tab[(1, .3)]).items()))
