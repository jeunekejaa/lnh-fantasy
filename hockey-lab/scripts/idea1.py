import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L, collections
d = pd.read_pickle('/home/claude/lab/base2.pkl')
# alignements par équipe-match, dans l'ordre
d = d.sort_values(['season', 'team', 'date', 'gameId'])
d['sh_avg'] = (d['c_pptoi'] / d['c_tpp']).where(d['c_tpp'] > 0).fillna(0)
d['toi_avg'] = (d['c_toi'] / d['n'].clip(lower=1)).where(d['n'] > 0).fillna(0)
d['off_avg'] = (3 * d['p_g'] + 2 * d['p_a']) 
rows = {}
for (s, t), x in d.groupby(['season', 'team'], sort=False):
    games = list(dict.fromkeys(x['gameId']))
    by = {g: x[x['gameId'] == g] for g in games}
    last = collections.deque(maxlen=5); info = {}
    for g in games:
        cur = by[g]; ids = set(cur['pid'])
        cnt = collections.Counter(p for L5 in last for p in L5)
        reg = {p for p, c in cnt.items() if c >= 4} if len(last) == 5 else set()
        absent = reg - ids
        fpp = sum(info[p][0] for p in absent); fF = sum(info[p][1] for p in absent if info[p][2] == 'F'); fD = sum(info[p][1] for p in absent if info[p][2] == 'D')
        foff = sum(info[p][3] for p in absent)
        rows[(s, g, t)] = (fpp, fF, fD, foff, len(absent))
        for p, sh, ta, gr, of in zip(cur['pid'], cur['sh_avg'], cur['toi_avg'], cur['grp'], cur['off_avg']): info[p] = (sh, ta, gr, of)
        last.append(ids)
A = pd.DataFrame([(s, g, t) + v for (s, g, t), v in rows.items()], columns=['season', 'gameId', 'team', 'fpp', 'fF', 'fD', 'foff', 'nab'])
d = d.merge(A, on=['season', 'gameId', 'team'], how='left')
print('matchs avec au moins un régulier absent', round((d['nab'] > 0).mean(), 3), '· part d\'AN libérée moyenne quand absent', round(d.loc[d['nab'] > 0, 'fpp'].mean(), 3))
# vérification du mécanisme : le temps de jeu et la part d'AN du joueur montent-ils vraiment ?
m = d['n'] >= 10
d['dTOI'] = d['toi'] / d['toi_avg'].replace(0, np.nan) - 1
d['dPP'] = d['ppsh'] - d['sh_avg']
for lo, hi in [(0, 0.01), (0.01, 0.3), (0.3, 0.7), (0.7, 5)]:
    s = m & (d['fpp'] >= lo) & (d['fpp'] < hi)
    print(f'  part d\'AN libérée {lo}-{hi}: n={int(s.sum())} · Δ part d\'AN du joueur {d.loc[s, "dPP"].mean():+.3f} · Δ temps de jeu {d.loc[s, "dTOI"].mean():+.3f}')
grp_t = d['grp'].map({'F': 12 * 15.5 * 60, 'D': 6 * 20.5 * 60})
fg = np.where(d['grp'] == 'F', d['fF'], d['fD'])
R_pp = (5 / (5 - d['fpp'].clip(0, 2.5))).fillna(1)
R_ev = (grp_t / (grp_t - pd.Series(fg, index=d.index).clip(0, grp_t * 0.4))).fillna(1)
OFF = ['g', 'a', 'sog']
def mk(dd, th):
    b1, b2 = th
    return L.fp_of(dd) + 2.85 * dd['p_ppp'] * (R_pp ** b1 - 1) + sum(L.SC[c] * dd['p_' + c] * (R_ev ** b2 - 1) for c in OFF)
L.loso(d, mk, [(a, b) for a in (0, .5, 1, 1.5, 2) for b in (0, .5, 1, 1.5)], 'absences des réguliers : AN (5/(5−F))^b1 + temps de jeu (T/(T−F))^b2')
# variante : la part libérée va surtout à ceux qui ne sont pas déjà sur la 1re vague
low = (1 - (d['sh_avg'] / 0.55).clip(0, 1))
def mk2(dd, b): return L.fp_of(dd) + 2.85 * dd['p_ppp'] * (((1 + d['fpp'] * low / (dd['sh_avg'] + 0.05)) ** 0.5) ** b - 1)
L.loso(d, mk2, [0, .1, .2, .35, .5, .75], 'variante : AN libérée vers la 2e vague')
d[['season', 'gameId', 'pid', 'fpp', 'fF', 'fD', 'nab']].to_pickle('/home/claude/lab/idea1.pkl')
