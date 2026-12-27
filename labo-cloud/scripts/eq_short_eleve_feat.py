"""Variables lisibles (unités naturelles) pour l'équation élève. Tout ce qui dépend des données (moyennes ligue, médianes)
est calculé sur les lignes d'entraînement seulement (masque tr)."""
import numpy as np, pandas as pd
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
L = '/home/claude/lab'

def load(s):
    D = pd.read_pickle(f'{L}/eq_cache/D.pkl'); lg = pd.read_pickle(f'{L}/eq_cache/lg_{s}.pkl')
    return pd.concat([D, lg[['xgp1', 'xp1', 'xgp2', 'xp2']]], axis=1)

def teacher_table():
    """Professeur hors-échantillon : (ridge196 + arbres)/2 pour les saisons 2016-2025 (chaque fichier t entraîné sur < t)."""
    out = []
    for t in range(2016, 2026):
        E = pd.read_pickle(f'{L}/eq_vs_tree/{t}.pkl'); H = pd.read_pickle(f'{L}/honest_v71ps_parts/{t}.pkl')
        M = E[['season', 'pid'] + ['int_' + c for c in ST]].merge(H[['season', 'pid'] + ['ps_' + c for c in ST]], on=['season', 'pid'])
        for c in ST: M['t_' + c] = (M['int_' + c] + M['ps_' + c]) / 2
        out.append(M[['season', 'pid'] + ['t_' + c for c in ST]])
    return pd.concat(out)

W = [(1, 5), (2, 4), (3, 3)]  # poids Marcel 5/4/3 sur les saisons s-1, s-2, s-3

def build(X, tr, R=None):
    """Retourne DataFrame de variables candidates. R = dict stat -> nb de matchs de « moyenne ligue » ajoutés (régression vers la moyenne)."""
    R = R or {}
    T = X[tr]; w = T['gp'].values
    F = pd.DataFrame(index=X.index)
    gpw = sum(a * X[f'gp{k}'].fillna(0) for k, a in W)
    F['exp'] = gpw / (5 + 4 + 3) / 82            # expérience récente (fraction de 3 saisons pleines, pondérée)
    for c in ST + ['toi', 'pp', 'att']:
        # moyenne de la ligue pour la stat (par position) sur l'entraînement
        num = sum(a * X[f'gp{k}'].fillna(0) * X[f'{c}{k}'].fillna(0) for k, a in W)
        mD = {d: np.average(T.loc[T.D == d, f'{c}1'].fillna(T[f'{c}1'].median()), weights=T.loc[T.D == d, 'gp']) for d in (0, 1)}
        lgv = X['D'].map(mD).astype(float)
        r = R.get(c, 150)
        F['M_' + c] = (num + r * lgv) / (gpw + r)  # taux « Marcel » : moyenne 5/4/3 régressée vers la ligue
    F['age'] = X['age'].fillna(T['age'].median())
    F['a27'] = F['age'] - 27; F['a27sq'] = F['a27'] ** 2; F['young'] = (F['age'] < 24).astype(float)
    F['old'] = np.clip(F['age'] - 30, 0, None)
    F['D'] = X['D'].astype(float)
    F['rook'] = X['gp1'].isna().astype(float) * X['gp2'].isna().astype(float)   # aucune des 2 dernières saisons en LNH
    F['gp1f'] = X['gp1'].fillna(0) / 82
    F['xp1'] = X['xp1'].fillna(0); F['xp_rook'] = F['xp1'] * F['rook']
    F['pick'] = np.log(X['pick'].fillna(200).clip(1, 250))
    F['car_best'] = X['car_best'].fillna(T['car_best'].quantile(.25))
    F['n_elite'] = X['n_elite'].fillna(0)
    F['last_gap'] = X['last_gap'].fillna(1).clip(1, 4) - 1
    F['net_toi'] = X['net_toi'].fillna(0); F['net_pp'] = X['net_pp'].fillna(0); F['dep_pp'] = X['dep_pp'].fillna(0)
    F['r_pp'] = X['r_pp'].fillna(T['r_pp'].median()).clip(1, 12); F['r_toi'] = X['r_toi'].fillna(T['r_toi'].median()).clip(1, 12)
    F['pre_ratio'] = (X['pre_ratio'].fillna(1).clip(.5, 1.5) - 1)
    F['pre_pts'] = X['pre_pts'].fillna(np.nan)
    F['pre_pts'] = (F['pre_pts'] - F['M_g'] - F['M_a']).where(X['pre_gp'] >= 2, 0).clip(-1.5, 1.5)  # surplus préparatoire de points
    # tendance : dernière saison vs moyenne Marcel, pour chaque stat (0 si pas de saison s-1)
    for c in ST + ['toi', 'pp']:
        F['d1_' + c] = (X[f'{c}1'] - F['M_' + c]).where(X['gp1'] >= 20, 0).fillna(0) * np.clip(X['gp1'].fillna(0) / 82, 0, 1)
    return F

def cands(F, c):
    """Liste de termes candidats pour la stat c (noms -> série)."""
    base = ['M_' + s for s in ST] + ['M_toi', 'M_pp', 'M_att', 'd1_' + c, 'd1_toi', 'd1_pp', 'exp', 'age', 'a27sq', 'young', 'old', 'D', 'rook',
            'gp1f', 'xp1', 'xp_rook', 'pick', 'car_best', 'n_elite', 'last_gap', 'net_toi', 'net_pp', 'dep_pp', 'r_pp', 'r_toi', 'pre_ratio', 'pre_pts']
    if c in ('g', 'a', 'ppp'): base += ['d1_g', 'd1_a', 'd1_ppp']
    C = {k: F[k] for k in dict.fromkeys(base)}
    m = F['M_' + c]
    for k in ['a27', 'young', 'old', 'D', 'M_pp', 'M_toi', 'exp', 'gp1f', 'pre_ratio', 'net_pp', 'net_toi', 'r_pp', 'car_best', 'last_gap']:
        C[f'M_{c}*{k}'] = m * F[k]
    C['M_pp*a27'] = F['M_pp'] * F['a27']; C['M_pp*D'] = F['M_pp'] * F['D']; C['M_toi*D'] = F['M_toi'] * F['D']
    C['M_pp*net_pp'] = F['M_pp'] * F['net_pp']; C['M_toi*a27'] = F['M_toi'] * F['a27']
    C['M_att*a27'] = F['M_att'] * F['a27']; C['M_sog*M_pp'] = F['M_sog'] * F['M_pp']
    C[f'M_{c}^2'] = m ** 2
    C['d1*exp'] = F['d1_' + c] * F['exp']
    return pd.DataFrame(C)

def wls(A, y, w):
    Aw = np.c_[np.ones(len(A)), A] * np.sqrt(w)[:, None]; return np.linalg.lstsq(Aw, y * np.sqrt(w), rcond=None)[0]

def forward(C, y, w, kmax=15):
    """Sélection pas-à-pas avant (moindres carrés pondérés). Retourne l'ordre d'entrée des termes."""
    Z = (C - C.mean()) / C.std().replace(0, 1); Z = Z.values; names = list(C.columns); sel = []
    sw = np.sqrt(w)
    for _ in range(kmax):
        best = None
        for j in range(len(names)):
            if j in sel: continue
            idx = sel + [j]; A = np.c_[np.ones(len(Z)), Z[:, idx]] * sw[:, None]
            b, res, *_ = np.linalg.lstsq(A, y * sw, rcond=None); e = ((A @ b - y * sw) ** 2).sum()
            if best is None or e < best[0]: best = (e, j)
        sel.append(best[1])
    return [names[j] for j in sel]
