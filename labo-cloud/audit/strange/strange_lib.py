"""Bibliotheque commune de Doctor Strange (reconstruite le 26 dec. 2026 a partir de j3_A_2026.py, xgv3_strange.py, j3_A_tune.py, j3_G_calc.py).
Situations joueur x saison x n (n-ieme match), variables sans fuite (matchs 1..n), cible r_fp = FP/match du reste de la saison, m = matchs restants.
Formule x0 (par stat) : SC[c] * (k*base_c*role + S_ewm) / (k + N_ewm), k = KAPP[c]*K[c] (KD si defenseur),
role = clip(TOI recent (demi-vie rh) / TOI an passe, 0,6-1,6)^r applique a g, a, sog, hit, blk ; base_c = ps_c * v7c / sum(SC*ps) (base v7.1 par stat)."""
import os, numpy as np, pandas as pd
L = os.environ.get('LAB', '/home/claude/lab') + '/'
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
KAPP = dict(g=20, a=50, ppp=50, shp=50, sog=5, hit=12, blk=50)
HLS = (0, 60, 40, 30, 20, 15, 10); ROLE = ('g', 'a', 'sog', 'hit', 'blk'); CUTS = (5, 10, 20, 30, 50)
APP = dict(K={c: 1 for c in ST}, KD={c: 1 for c in ST}, H={c: 0 for c in ST}, r=0.5, rh=0)          # formule de l'app (Xavier)
# reglage final attendu (2026-27, appris sur 2016-2025) : sert de controle
FINAL = dict(K=dict(g=2, a=1, ppp=1, shp=.5, sog=1.5, hit=1.5, blk=.5), KD=dict(g=3, a=1, ppp=.5, shp=5, sog=1.5, hit=1, blk=1),
             H=dict(g=30, a=60, ppp=0, shp=0, sog=30, hit=20, blk=40), r=0.5, rh=10)
XG_COLS = ['fin', 'onl', 'ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car']
NEW = ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']
BX = ['X0h', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl']                 # Xavier + xG
BS = ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl'] + NEW           # Strange
SKC = ['pid', 'gameId', 'gameDate', 'team', 'grp', 'toi', 'g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk', 'fp']
XG_SRC = {'v4': L + 'xg_v4/player_games.pkl', 'mp': L + 'xg_mp/player_games.pkl'}

def load_P():
    """Une ligne par patineur x match (saison reguliere), toi en MINUTES, k = rang du match dans la saison du joueur. Source : sk.pkl."""
    sk = pd.read_pickle(L + 'sk.pkl')
    P = sk[['pid', 'season', 'gameId', 'gameDate', 'team', 'grp', 'toi', 'g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk']].copy()
    P['toi'] = P.toi / 60.0; P = P[P.toi > 0]
    P['fp'] = sum(SC[c] * P[c] for c in ST)
    P = P.sort_values(['pid', 'season', 'gameDate', 'gameId']).reset_index(drop=True); P['k'] = P.groupby(['pid', 'season']).cumcount() + 1
    return P

def load_pg(src):
    f = XG_SRC[src]
    if not os.path.exists(f): return None
    return pd.read_pickle(f)[['pid', 'gameId', 'ixg', 'ongf', 'onxgf', 'igoals', 'a1', 'a2']]

def career_table(pg, P):
    """Totaux par joueur-saison depuis la table xG (pour ipp_car, ppg_car : saisons < y)."""
    return pg.merge(P[['pid', 'gameId', 'season']], on=['pid', 'gameId']).groupby(['pid', 'season']).agg(
        g=('igoals', 'sum'), a1=('a1', 'sum'), a2=('a2', 'sum'), ongf=('ongf', 'sum'), gp=('gameId', 'size')).reset_index()

def career(Wc, y):
    w = Wc[Wc.season < y].groupby('pid')[['g', 'a1', 'a2', 'ongf', 'gp']].sum()
    return pd.DataFrame({'pid': w.index.values, 'ipp_car': ((w.g + w.a1 + w.a2) / w.ongf.where(w.ongf >= 20)).values,
                         'ppg_car': ((w.g + w.a1 + w.a2) / w.gp).where(w.gp >= 40).values})

def base(y):
    """Base d'avant-saison v7.1 par stat : b_c = ps_c * v7c / sum(SC*ps). Manquante si le joueur n'a pas de ligne v7.1 (pas 0)."""
    f = L + f'honest_v71ps_parts/{y}.pkl'
    if not os.path.exists(f): return pd.DataFrame(columns=['pid'] + ['b_' + c for c in ST])
    V = pd.read_pickle(f); t = sum(SC[c] * V['ps_' + c] for c in ST)
    for c in ST: V['b_' + c] = V['ps_' + c] * V.v7c / t.where(t > 0)
    return V[['pid'] + ['b_' + c for c in ST]]

def ewm_grp(x, newg, lam):
    S = np.zeros(len(x)); N = np.zeros(len(x)); s = n = 0.0
    for i in range(len(x)):
        if newg[i]: s = n = 0.0
        s = lam * s + x[i]; n = lam * n + 1; S[i] = s; N[i] = n
    return S, N

def toily(T):
    q = T.groupby('pid').agg(toi_ly=('toi', 'mean'), gp=('toi', 'size')); return q[q.gp >= int(os.environ.get('TOILY_GP', 10))][['toi_ly']].reset_index()

def feats_core(T, y, toi_ly, cuts=CUTS, last=False):
    """Variables sans xG (j3_A_2026.feats). T = matchs d'UNE saison (colonnes SKC). Retourne (C = lignes aux coupes, T complet trie)."""
    T = T.sort_values(['pid', 'gameDate', 'gameId']).reset_index(drop=True); g = T.groupby('pid'); T['k'] = g.cumcount() + 1
    T['pts'] = T.g + T.a
    T['t10'] = g.toi.transform(lambda x: x.rolling(10, min_periods=5).sum()); T['p10'] = g.pts.transform(lambda x: x.rolling(10, min_periods=5).sum())
    T['toi10'] = T.t10 / 10; T['pts60'] = T.p10 / T.t10 * 60
    gg = T.groupby(['gameId', 'team', 'grp'])
    T['rk_p'] = gg.pts60.rank(ascending=False); T['rk_t'] = gg.toi10.rank(ascending=False); T['merit_pts'] = T.rk_t - T.rk_p
    T['rk'] = gg.toi.rank(ascending=False); g = T.groupby('pid')
    T['rk5'] = g.rk.transform(lambda x: x.rolling(5, min_periods=3).mean()); T['rk_prev5'] = T.groupby('pid').rk5.shift(5)
    T['rk_all'] = g.rk.transform(lambda x: x.expanding().mean()); T['d_rk5'] = T.rk_prev5 - T.rk5
    T['promo'] = (T.d_rk5 >= 2).astype(float); T['demo'] = (T.d_rk5 <= -2).astype(float); T['rk_vs_all'] = T.rk_all - T.rk5
    g = T.groupby('pid')
    for c in ST + ['toi', 'fp']: T['o_' + c] = g[c].cumsum()
    newg = np.r_[True, T.pid.values[1:] != T.pid.values[:-1]]
    for hl in HLS[1:]:
        lam = 0.5 ** (1 / hl)
        for c in ST + ['toi']:
            S, N = ewm_grp(T[c].values.astype(float), newg, lam); T[f'S{hl}_{c}'] = S
        T[f'N{hl}'] = N
    T['N_tot'] = g.k.transform('max'); T['cumfp'] = g.fp.cumsum(); T['totfp'] = g.fp.transform('sum')
    T['m'] = T.N_tot - T.k; T['r_fp'] = (T.totfp - T.cumfp) / T.m.replace(0, np.nan)
    for c in ST: T['r_' + c] = (g[c].transform('sum') - T['o_' + c]) / T.m.replace(0, np.nan)
    T['next_date'] = g.gameDate.shift(-1)
    C = T[T.k == T.N_tot].copy() if last else T[T.k.isin(cuts)].copy()
    C['n'] = C.k; C['season'] = y; C['F'] = (C.grp != 'D').astype(int); C['o_fp'] = sum(SC[c] * C['o_' + c] for c in ST) / C.n
    C = C.merge(base(y), on='pid', how='left').merge(toi_ly, on='pid', how='left')
    C['base_fp_h'] = sum(SC[c] * C['b_' + c] for c in ST)
    return C, T

def add_xg(C, T, pg, Wc, y):
    """Variables xG / chance (fin, onl, ipp, ipp_car, d_ipp, kluck, d_car) pour une source xG (xgv3_strange.build)."""
    C = C.drop(columns=[c for c in XG_COLS + ['ppg_car'] if c in C], errors='ignore')
    X = T[['pid', 'gameId', 'k', 'g', 'a']].merge(pg[['pid', 'gameId', 'ixg', 'ongf', 'onxgf']], on=['pid', 'gameId'], how='left').sort_values(['pid', 'k'])
    gb = X.groupby('pid'); cov = X.ixg.notna()
    for c in ['g', 'a', 'ixg', 'ongf', 'onxgf']: X['c_' + c] = gb[c].transform(lambda x: x.fillna(0).cumsum())
    X['c_cov'] = cov.groupby(X.pid).cumsum()
    C = C.merge(X[['pid', 'k', 'c_g', 'c_a', 'c_ixg', 'c_ongf', 'c_onxgf', 'c_cov']], on=['pid', 'k'], how='left')
    n = C.n; ok = C.c_cov > 0                                       # aucune donnee xG sur les n matchs -> manquant (pas 0)
    C['fin'] = ((C.c_g - C.c_ixg) / n).where(ok); C['onl'] = ((C.c_ongf - C.c_onxgf) / n).where(ok)
    C['ipp'] = ((C.c_g + C.c_a) / C.c_ongf.replace(0, np.nan)).where(ok)
    C = C.merge(career(Wc, y), on='pid', how='left'); C['d_ipp'] = C.ipp - C.ipp_car
    C['kluck'] = (C.ipp_car * C.c_ongf - (C.c_g + C.c_a)) / n; C['d_car'] = (C.c_g + C.c_a) / n - C.ppg_car
    return C.drop(columns=['c_g', 'c_a', 'c_ixg', 'c_ongf', 'c_onxgf', 'c_cov'])

def x0row(C, b, parts=False):
    isD = (C.F == 0).values; rh = b['rh']; toi_r = (C[f'S{rh}_toi'] / C[f'N{rh}']) if rh else C.o_toi / C.n
    role = ((toi_r / C.toi_ly).clip(.6, 1.6) ** b['r']).fillna(1.0); out = 0; P = {}
    for c in ST:
        h = b['H'][c]; S = C[f'S{h}_{c}'] if h else C['o_' + c]; N = C[f'N{h}'] if h else C.n
        k = KAPP[c] * np.where(isD, b['KD'][c], b['K'][c]); bb = C['b_' + c] * (role if c in ROLE else 1.0)
        P[c] = SC[c] * (k * bb + S) / (k + N); out = out + P[c]
    return (out, P) if parts else out

def err(x, C, mask=None):
    """Erreur de reference : moyenne de |prediction - r_fp| x m (FP du reste de saison), lignes avec cible."""
    e = (np.abs(np.asarray(x) - C.r_fp.values) * C.m.values); ok = ~np.isnan(e)
    if mask is not None: ok &= np.asarray(mask)
    return e[ok].mean()

def mk(D, cols):
    """Matrice du ridge : colonnes + interactions c/sqrt(n) (nommees c_x), sauf n et F (cf. j3_A_hist_spec.raw, j3_G_calc.contrib)."""
    X = D[cols].astype(float).copy(); rn = np.sqrt(D.n.astype(float))
    for c in cols:
        if c not in ('n', 'F'): X[c + '_x'] = D[c].astype(float) / rn
    return X
