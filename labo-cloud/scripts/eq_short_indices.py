"""Piste « indices » : quelques indices composites lisibles -> équation courte par stat.
Règle chronologique : pour tester s, tout (moyennes, K, pondérations, coefficients) est appris sur season < s, gp >= 20.
Usage : python3 scripts/eq_short_indices.py [VARIANTE]
"""
import sys, os, json, itertools
import numpy as np, pandas as pd

OUT = '/home/claude/lab/eq_short/indices'; os.makedirs(OUT, exist_ok=True)
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
D0 = pd.read_pickle('/home/claude/lab/eq_cache/D.pkl')
# temps de jeu / part d'AN RÉELS de la saison s = toi1/pp1 de la ligne (s+1) du même joueur (connus avant s+1 -> sert seulement de cible d'entraînement)
nx = D0[['season', 'pid', 'toi1', 'pp1', 'gp1']].copy(); nx['season'] -= 1
nx = nx.rename(columns={'toi1': 'toi_act', 'pp1': 'pp_act', 'gp1': 'gp_chk'})
D0 = D0.merge(nx, on=['season', 'pid'], how='left')
D0.loc[D0.gp_chk != D0.gp, ['toi_act', 'pp_act']] = np.nan

WGRID = [(1, .5, .25), (1, .6, .3), (1, .7, .45), (1, .4, .15)]
KGRID = {'toi': [5, 10, 20, 40, 80], 'pp': [5, 10, 20, 40, 80]}     # en équivalents-matchs pour TOI et part d'AN
KST = {c: [50, 100, 200, 400, 800, 1600, 3200] for c in ST}          # en minutes (part d'AN×match pour ppp)
KST['ppp'] = [2, 5, 10, 20, 40, 80]


def wls(X, y, w, lam=0.0):
    X1 = np.column_stack([np.ones(len(X)), X]); W = w[:, None]
    A = X1.T @ (X1 * W) + lam * np.diag([0] + [1] * X.shape[1]); b = X1.T @ (w * y)
    return np.linalg.solve(A, b)


def pred(beta, X): return beta[0] + X @ beta[1:]


def mae(y, p, w): return np.average(np.abs(y - p), weights=w)


def shrunk(X, col, wts, K, prior, expo=None):
    """moyenne pondérée sur 3 saisons (poids wts × matchs [× exposition]) ramenée vers prior avec K."""
    num = K * prior; den = np.full(len(X), float(K))
    for k, wk in zip((1, 2, 3), wts):
        gp = X[f'gp{k}'].fillna(0).values; v = X[f'{col}{k}'].values
        e = gp * wk * (X[expo + str(k)].fillna(0).values if expo else 1)
        ok = np.isfinite(v) & (e > 0); num = num + np.where(ok, e * np.nan_to_num(v), 0); den = den + np.where(ok, e, 0)
    return num / den, den - K


class Model:
    def __init__(s_, X, tr, var='base'):
        s_.var = var; s_.tr = tr; s_.X = X
    # ---------- Opportunité : minutes et part d'AN attendues
    def opp(s_, X, tr, kind):
        col = 'toi' if kind == 'toi' else 'pp'; act = col + '_act'
        m = tr & X[act].notna().values; y = X.loc[m, act].values; w = X.loc[m, 'gp'].values.astype(float)
        nohist = X['gp1'].isna() & X['gp2'].isna() & X['gp3'].isna()
        best = None
        for wts in WGRID:
            for K in KGRID[kind]:
                pri = {d: np.average(X.loc[m & nohist.values & (X.D == d).values, act], weights=X.loc[m & nohist.values & (X.D == d).values, 'gp']) for d in (0, 1)}
                prior = np.where(X.D == 1, pri[1], pri[0])
                lvl, n = shrunk(X, col, wts, K, prior)
                F = s_.oppfeat(X, lvl, kind)
                b = wls(F[m], y, w); e = mae(y, pred(b, F[m]), w)
                if best is None or e < best[0]: best = (e, wts, K, b, pri)
        e, wts, K, b, pri = best
        prior = np.where(X.D == 1, pri[1], pri[0]); lvl, _ = shrunk(X, col, wts, K, prior)
        F = s_.oppfeat(X, lvl, kind); out = np.clip(pred(b, F), 0, None)
        return out, dict(wts=wts, K=K, beta=b, prior=pri, names=s_.oppnames(kind)), lvl

    @staticmethod
    def oppnames(kind):
        return ['niveau', 'rang', 'libéré', 'jeune', 'prépa']

    @staticmethod
    def oppfeat(X, lvl, kind):
        if kind == 'toi':
            rk = X['r_toi'].fillna(X['r_toi'].median()).values; lib = X['net_toi'].values / 10
        else:
            rk = X['r_pp'].fillna(X['r_pp'].median()).values; lib = X['net_pp'].values
        young = np.clip(25 - X['age'].values, 0, 6)
        pr = np.clip(X['pre_ratio'].values, 0.5, 1.5); pre = np.where(np.isfinite(pr), pr - 1, 0)
        return np.column_stack([lvl, np.log(rk), lib, young, pre])

    # ---------- équation par stat
    def statfeat(s_, X, c, T, rel, E, Eppp, prior_c):
        age = X['age'].values
        P = T * E
        young = np.clip(25 - age, 0, 6); old = np.clip(age - 30, 0, 8)
        xp = X['xp1'].values; xpm = 0.25; xr = np.where(np.isfinite(xp), xp - xpm, 0) * (1 - rel)
        nohist = (X['gp1'].isna() & X['gp2'].isna() & X['gp3'].isna()).values
        lastc = X['last_' + c].values
        ret = np.where(nohist & np.isfinite(lastc), lastc - prior_c * E, 0)          # retour après ≥ 4 ans d'absence
        cols = [P, P * young, P * old, E, X['D'].values * E, xr * E]
        names = ['P=T×E', 'P×jeune', 'P×vieux', 'E', 'D×E', 'Recrue×E']
        if s_.var in ('full',) or True:
            cols += [ret]; names += ['retour']
        return np.column_stack(cols), names

    def fit_predict(s_, te):
        X, tr = s_.X, s_.tr
        info = {}
        Etoi, info['toi'], lt = s_.opp(X, tr, 'toi'); Epp, info['pp'], lp = s_.opp(X, tr, 'pp')
        X = X.copy(); X['Etoi'] = Etoi; X['Epp'] = Epp
        w = X.loc[tr, 'gp'].values.astype(float)
        out = {}
        for c in ST:
            y = X.loc[tr, 'y_' + c].values
            if c == 'ppp':
                expo, E = 'pp', Epp; rate = {k: X[f'ppp{k}'] / X[f'pp{k}'].where(X[f'pp{k}'] > 0.02) for k in (1, 2, 3)}
            else:
                expo, E = 'toi', Etoi / 60; rate = {k: X[f'{c}{k}'] / X[f'toi{k}'] * 60 for k in (1, 2, 3)}
            Xr = X[[f'gp{k}' for k in (1, 2, 3)] + [f'{expo}{k}' for k in (1, 2, 3)]].copy()
            for k in (1, 2, 3):
                Xr[f'r{k}'] = rate[k].values
                if expo == 'pp': Xr[f'pp{k}'] = Xr[f'pp{k}'].where(Xr[f'pp{k}'] > 0.02, 0)
            # moyenne de la position (taux par 60 / par part d'AN), apprise sur l'entraînement
            pri = {}
            for d in (0, 1):
                mm = tr & (X.D == d).values
                ex = (X.loc[mm, 'gp'] * (X.loc[mm, 'toi_act'] / 60 if expo == 'toi' else X.loc[mm, 'pp_act'])).values
                ok = np.isfinite(ex) & (ex > 0)
                pri[d] = (X.loc[mm, 'y_' + c].values * X.loc[mm, 'gp'].values)[ok].sum() / ex[ok].sum()
            prior = np.where(X.D == 1, pri[1], pri[0])
            best = None
            for wts in WGRID:
                for K in KST[c]:
                    T, n = shrunk(Xr, 'r', wts, K / (60 if expo == 'toi' else 1) if False else K, prior, expo=expo)
                    rel = n / (n + K)
                    F, names = s_.statfeat(X, c, T, rel, E, Epp, prior)
                    b = wls(F[tr], y, w, lam=1e-6); e = mae(y, pred(b, F[tr]), w)
                    if best is None or e < best[0]: best = (e, wts, K, b)
            e, wts, K, b = best
            T, n = shrunk(Xr, 'r', wts, K, prior, expo=expo); rel = n / (n + K)
            F, names = s_.statfeat(X, c, T, rel, E, Epp, prior)
            out[c] = np.clip(pred(b, F[te]), 0, None)
            info[c] = dict(wts=wts, K=K, beta=b, names=names, prior=pri)
            X['T_' + c] = T; X['rel_' + c] = rel
        return out, info, X


if __name__ == '__main__':
    var = sys.argv[1] if len(sys.argv) > 1 else 'base'
    seasons = [int(a) for a in sys.argv[2:]] or list(range(2016, 2027))
    for s in seasons:
        L = pd.read_pickle(f'/home/claude/lab/eq_cache/lg_{s}.pkl')
        X = pd.concat([D0.drop(columns=[c for c in L.columns if c in D0.columns]), L.reset_index(drop=True)], axis=1)
        tr = ((X.season < s) & (X.gp >= 20)).values; te = (X.season == s).values
        M = Model(X, tr, var); out, info, XX = M.fit_predict(te)
        R = X.loc[te, ['season', 'pid', 'gp']].copy()
        for c in ST: R['pred_' + c] = out[c]
        for c in ST: R['T_' + c] = XX.loc[te, 'T_' + c].values
        R['Etoi'] = XX.loc[te, 'Etoi'].values; R['Epp'] = XX.loc[te, 'Epp'].values
        os.makedirs(f'{OUT}/{var}', exist_ok=True)
        R.to_pickle(f'{OUT}/{var}/{s}.pkl'); pd.to_pickle(info, f'{OUT}/{var}/info_{s}.pkl')
        print(s, {c: (info[c]['wts'][1:], info[c]['K']) for c in ST}, 'toi', info['toi']['wts'][1:], info['toi']['K'], flush=True)
