import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
d = pd.read_pickle('/home/claude/lab/base2.pkl').merge(pd.read_pickle('/home/claude/lab/idea2.pkl'), on=['season', 'gameId', 'pid'], how='left')
gl = pd.read_pickle('/home/claude/lab/gl.pkl')
for c in ['saves', 'shotsAgainst']: gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
lg = gl.groupby('season').apply(lambda x: x['saves'].sum() / x['shotsAgainst'].sum())
OFF = ['g', 'a', 'ppp', 'shp']
def mkf(f):
    f = f.fillna(1).clip(0.6, 1.6)
    return lambda dd, b: L.fp_of(dd) + sum(L.SC[c] * dd['p_' + c] * (f ** b - 1) for c in OFF)
lgs = d['season'].map(lg)
# équipe adverse : % d'arrêts de l'équipe jusqu'ici (tous ses gardiens), ramené à la ligue (K tirs)
for KT in (1500, 3000):
    tsv = 1 - (d['c_ga'].fillna(0) + KT * (1 - lgs)) / (d['c_sa'].fillna(0) + KT)
    L.loso(d, mkf((1 - tsv) / (1 - lgs)), [0, .5, 1, 1.5, 2], f'% d\'arrêts de l\'équipe adverse (K={KT}), sans gardien précis')
for KS in (3000, 5000):
    if KS == 5000:
        continue
    L.loso(d, mkf((1 - d['sv3000']) / (1 - lgs)), [0, .5, 1, 1.25, 1.5, 2, 2.5], 'gardien partant adverse vs la ligue (K=3000)')
# les deux : équipe + écart du partant vs son équipe
tsv = 1 - (d['c_ga'].fillna(0) + 3000 * (1 - lgs)) / (d['c_sa'].fillna(0) + 3000)
ft = ((1 - tsv) / (1 - lgs)).fillna(1).clip(.6, 1.6); fr = ((1 - d['sv3000']) / (1 - d['tmsv3000'])).fillna(1).clip(.6, 1.6)
grid = [(a, b) for a in (0, .5, 1, 1.5) for b in (0, .5, 1)]
L.loso(d, lambda dd, th: L.fp_of(dd) + sum(L.SC[c] * dd['p_' + c] * (ft ** th[0] * fr ** th[1] - 1) for c in OFF), grid, 'équipe adverse + partant vs son équipe')
