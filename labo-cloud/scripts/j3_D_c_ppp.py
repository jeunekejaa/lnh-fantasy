# j3 (D_secondaires) (c) : correction PPP par NOS signaux d'AN (idee 06), refaite sur la base de Doctor Strange
# (formule v4 re-reglee, base 100 % v7.1 par stat, reglages kodo12/x0_v7ps.pkl) au lieu de l'ancien X0_ppp. Ridge ET arbres (famtest d'origine).
# Validation : la formule Strange complete recalculee ici doit redonner X0sh de OF9_honnete.
import sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/scripts'); from famtest import famtest
L = '/home/claude/lab/'; O_ = L + 'jan3/D_secondaires/'
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); KAPP = dict(g=20, a=50, ppp=50, shp=50, sog=5, hit=12, blk=50); ST = list(SC)
Q = pd.read_pickle(L + 'kodo12/OF9_honnete.pkl').reset_index(drop=True)
F6 = pd.read_pickle(L + 'kodo_idees/06_changements_14j/feat.pkl')
Q = Q.merge(F6, on=['pid', 'season', 'n'], how='left')
A = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(L + 'honest_v71ps_parts/*.pkl'))])[['season', 'pid', 'v7c'] + ['ps_' + c for c in ST]]
Q = Q.merge(A, on=['season', 'pid'], how='left')
tot = sum(SC[c] * Q['ps_' + c] for c in ST)
for c in ST: Q['bs_' + c] = (Q['ps_' + c] * (Q.v7c / tot)).fillna(Q['b_' + c])        # base B7 (= set_base(B7, 1.0))
# sommes exponentielles a chaque situation (n-ieme match), vectorisees
P = pd.read_pickle(L + 'kodo12/P.pkl')[['pid', 'season', 'gameId', 'k', 'toi'] + [c for c in ST if c not in ('ppp', 'shp')]]
sk = pd.read_pickle(L + 'sk.pkl')[['pid', 'gameId', 'ppp', 'shp']]; P = P.merge(sk, on=['pid', 'gameId'], how='left').fillna({'ppp': 0, 'shp': 0}); del sk
P = P.sort_values(['pid', 'season', 'k']).reset_index(drop=True)
idx = P.groupby(['pid', 'season']).cumcount().values.astype(float)
def ewm_at(col, hl):
    lam = 1.0 if hl == 0 else 0.5 ** (1 / hl); x = P[col].values.astype(float)
    if hl == 0: S = P.assign(_x=x).groupby(['pid', 'season'])._x.cumsum().values; N = idx + 1
    else:
        S = lam ** idx * P.assign(_x=x * lam ** (-idx)).groupby(['pid', 'season'])._x.cumsum().values
        N = (1 - lam ** (idx + 1)) / (1 - lam)
    D = pd.DataFrame({'pid': P.pid, 'season': P.season, 'n': P.k, 'S': S, 'N': N}); D = D[D.n.isin([5, 10, 20, 30, 50])]
    return Q[['pid', 'season', 'n']].merge(D, on=['pid', 'season', 'n'], how='left')
chs = pickle.load(open(L + 'kodo12/x0_v7ps.pkl', 'rb')); cache = {}
def E(col, hl):
    if (col, hl) not in cache: cache[(col, hl)] = ewm_at(col, hl)
    return cache[(col, hl)]
isD = (Q.F == 0).values
Q['X0sh_re'] = np.nan; Q['X0p_s'] = np.nan
for s in range(2016, 2026):
    b = chs[('v7.1 par stat', max(s, 2018))]; m_ = (Q.season == s).values
    rt = E('toi', b['rh']); role = (((rt.S / rt.N) / Q.toi_ly).clip(.6, 1.6) ** b['r']).fillna(1.0).values
    out = 0
    for c in ST:
        R = E(c, b['H'][c]); bb = Q['bs_' + c].values * (role if c in ('g', 'a', 'sog', 'hit', 'blk') else 1.0)
        k = KAPP[c] * np.where(isD, b['KD'][c], b['K'][c]); comp = (k * bb + R.S.values) / (k + R.N.values)
        out = out + SC[c] * comp
        if c == 'ppp': Q.loc[m_, 'X0p_s'] = .5 * comp[m_]
    Q.loc[m_, 'X0sh_re'] = out[m_]
ok = Q[['X0sh', 'X0sh_re']].dropna()
print(f'validation formule Strange : corr {np.corrcoef(ok.X0sh, ok.X0sh_re)[0,1]:.6f}, ecart abs moyen {np.abs(ok.X0sh - ok.X0sh_re).mean():.5f} FP/match (n={len(ok)})', flush=True)
Q['X0p'] = .5 * Q.X0_ppp; Q['r_ppp5'] = .5 * Q.r_ppp; Q['f20_ppp5'] = .5 * Q.f20_ppp; Q['b_ppp_s'] = Q.bs_ppp
for x0 in ('X0p', 'X0p_s'):
    e = ((Q[x0] - Q.r_ppp5).abs() * Q.m)[Q.season >= 2018].mean(); print(f'  erreur PPP brute (0,5 x PPP x m) {x0:6s} : {e:.4f}', flush=True)
NEW = ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']
SB = ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl'] + NEW
OURS = ['prk5', 'd_prk', 'pp1_now', 'pp1_up', 'pp1_down', 'pp3', 'd_pp3_season']
PB_old = SB + ['o_ppp', 'b_ppp', 'pp_n', 'pp_ly']; PB_new = SB + ['o_ppp', 'b_ppp_s', 'X0p_s', 'pp_n', 'pp_ly']
res = {}
print('\n--- PPP reste de saison (cible 0,5 x PPP/match, poids = matchs restants)', flush=True)
res['old_rest'] = famtest(Q, OURS, 'ANCIENNE base (X0_ppp) : nos AN', base=PB_old, x0='X0p', target='r_ppp5')[0]
res['new_rest'] = famtest(Q, OURS, 'BASE STRANGE (X0p_s) : nos AN', base=PB_new, x0='X0p_s', target='r_ppp5')[0]
Z = Q[Q.f20_ppp.notna() & (Q.m20 >= 5)].copy()
print('\n--- PPP 20 matchs suivants', flush=True)
res['old_20'] = famtest(Z, OURS, 'ANCIENNE base : nos AN', base=PB_old, x0='X0p', target='f20_ppp5', weight='m20')[0]
res['new_20'] = famtest(Z, OURS, 'BASE STRANGE : nos AN', base=PB_new, x0='X0p_s', target='f20_ppp5', weight='m20')[0]
pickle.dump(res, open(O_ + 'c_ppp_res.pkl', 'wb'))
Q[['pid', 'season', 'n', 'X0p_s', 'X0sh_re']].to_pickle(O_ + 'c_X0p_s.pkl')
