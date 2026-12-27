"""Piste « indices » v5 : indices composites lisibles -> équation courte par stat (≤ 15 termes).
Règle chronologique : pour tester s, tout (moyennes de position, K, pondérations, coefficients) est appris sur season < s, gp >= 20.
Choix de (pondérations, K) de chaque Talent : validation interne = 3 dernières saisons d'entraînement (ajusté sur les précédentes).
Usage : python3 scripts/eq_short_indices2.py VARIANTE saison [saison ...]
"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/scripts')
from eq_short_indices import D0, SC, ST, wls, pred, mae, shrunk, prospect, Model, aux_rate, posmean, WGRID, KST

OUT = '/home/claude/lab/eq_short/indices'
LAM = 1e-4


def opp_model(X, tr):
    M = Model(X, tr); Etoi, itoi, _ = M.opp(X, tr, 'toi'); Epp, ipp, _ = M.opp(X, tr, 'pp')
    return Etoi, Epp, itoi, ipp


def talent(X, c, wts, K, prior):
    if c == 'ppp':
        Xr = pd.DataFrame({f'gp{k}': X[f'gp{k}'] for k in (1, 2, 3)})
        for k in (1, 2, 3):
            ok = X[f'pp{k}'] > 0.02
            Xr[f'pp{k}'] = X[f'pp{k}'].where(ok, 0); Xr[f'r{k}'] = (X[f'ppp{k}'] / X[f'pp{k}']).where(ok)
        return shrunk(Xr, 'r', wts, K, prior, expo='pp')
    Xr = pd.DataFrame({f'gp{k}': X[f'gp{k}'] for k in (1, 2, 3)})
    for k in (1, 2, 3):
        Xr[f'toi{k}'] = X[f'toi{k}']; Xr[f'r{k}'] = X[f'{c}{k}'] / X[f'toi{k}'] * 60
    return shrunk(Xr, 'r', wts, K, prior, expo='toi')


TERMS = {  # termes de chaque équation (en plus de la constante)
    'g': ['P', 'Pj', 'Pv', 'E', 'QNE', 'NE', 'N2E', 'VFE', 'PPF', 'PedP', 'EliP', 'ret'],
    'a': ['P', 'Pj', 'Pv', 'E', 'DE', 'QNE', 'NE', 'N2E', 'CrE', 'Pppp', 'PedP', 'EliP', 'ret'],
    'ppp': ['P', 'Pj', 'Pv', 'E', 'DE', 'QNE', 'NE', 'N2E', 'CrPP', 'PedP', 'EliP', 'ret'],
    'shp': ['P', 'Pj', 'Pv', 'E', 'NE', 'PedP'],
    'sog': ['P', 'Pj', 'Pv', 'E', 'DE', 'QNE', 'NE', 'N2E', 'PedP', 'ret'],
    'hit': ['P', 'Pj', 'Pv', 'E', 'DE', 'QNE', 'NE', 'N2E', 'ret'],
    'blk': ['P', 'Pj', 'Pv', 'E', 'DE', 'NE', 'N2E', 'ret'],
}
LABEL = dict(P='P = Talent×Minutes', Pj='P×Jeunesse', Pv='P×Vieillesse', E='Minutes/60', DE='Défenseur×Minutes/60',
             QNE='Espoir×Nouveau×Minutes/60', NE='Nouveau×Minutes/60', N2E='PeuVu×Minutes/60', VFE='Volume×Finition×Minutes/60',
             PPF='TalentAN×PartAN×Finition', Pppp='P_ppp (projection AN)', CrE='Création×Minutes/60', CrPP='Création×PartAN',
             PedP='Pedigree×P', EliP='Élite×P', ret='Retour (≥4 ans)')


def build(X, c, T, A, prior_c):
    """matrice des termes ; A = dict des indices communs."""
    E = A['Epp'] if c == 'ppp' else A['E']; P = T * E
    lastc = X['last_' + c].values
    ret = np.where(A['nohist'] & np.isfinite(lastc), lastc - prior_c * E, 0)
    t = dict(P=P, Pj=P * A['jeune'], Pv=P * A['vieux'], E=E, DE=X['D'].values * E, QNE=A['Q'] * A['N'] * E, NE=A['N'] * E, N2E=A['N2'] * E,
             VFE=A['Vol'] * A['Fin'] * A['E'], PPF=A['T_ppp'] * A['Epp'] * A['Fin'], Pppp=A['P_ppp'], CrE=A['Cr'] * A['E'], CrPP=A['Cr'] * A['Epp'],
             PedP=A['Ped'] * P, EliP=A['Eli'] * P, ret=ret)
    return np.column_stack([t[k] for k in TERMS[c]])


def run(s, var):
    L = pd.read_pickle(f'/home/claude/lab/eq_cache/lg_{s}.pkl')
    X = pd.concat([D0.drop(columns=[c for c in L.columns if c in D0.columns]), L.reset_index(drop=True)], axis=1)
    tr = ((X.season < s) & (X.gp >= 20)).values; te = (X.season == s).values
    ts = sorted(X.season[tr].unique()); val = tr & X.season.isin(ts[-3:]).values; fit0 = tr & ~val
    w = X['gp'].values.astype(float)
    info = {}
    X['Q'], info['Q'] = prospect(X, tr)
    Etoi, Epp, info['toi'], info['pp'] = opp_model(X, tr)
    nh = X[['gp1', 'gp2', 'gp3']].fillna(0).sum(axis=1).values
    age = X['age'].values
    A = dict(E=Etoi / 60, Epp=Epp, Q=X['Q'].values, N=np.exp(-nh / 40), N2=np.exp(-nh / 150), jeune=np.clip(25 - age, 0, 6), vieux=np.clip(age - 30, 0, 8),
             nohist=nh == 0)
    # indices auxiliaires (paramètres fixes, lisibles)
    W0 = (1, .6, .3)
    prior_pos = {}
    for c in ST:
        expo = (X['gp'] * (X['pp_act'] if c == 'ppp' else X['toi_act'] / 60)).values; num = (X['y_' + c] * X['gp']).values
        pri = {d: num[tr & (X.D == d).values & np.isfinite(expo) & (expo > 0)].sum() / expo[tr & (X.D == d).values & np.isfinite(expo) & (expo > 0)].sum() for d in (0, 1)}
        prior_pos[c] = (pri, np.where(X.D == 1, pri[1], pri[0]))
    pr_pts = prior_pos['g'][1] + prior_pos['a'][1]
    A['Cr'], _ = aux_rate(X, ['g', 'a'], W0, 800, pr_pts)
    A['Vol'], _ = talent(X, 'sog', W0, 200, prior_pos['sog'][1])
    sh = {d: sum((X.loc[tr & (X.D == d).values, f'g{k}'] * X.loc[tr & (X.D == d).values, f'gp{k}']).sum() for k in (1, 2, 3)) /
          sum((X.loc[tr & (X.D == d).values, f'sog{k}'] * X.loc[tr & (X.D == d).values, f'gp{k}']).sum() for k in (1, 2, 3)) for d in (0, 1)}
    Xs = pd.DataFrame({f'gp{k}': X[f'gp{k}'] for k in (1, 2, 3)})
    for k in (1, 2, 3): Xs[f'e{k}'] = X[f'sog{k}']; Xs[f'r{k}'] = X[f'g{k}'] / X[f'sog{k}'].where(X[f'sog{k}'] > 0)
    A['Fin'], _ = shrunk(Xs, 'r', (1, 1, 1), 300, np.where(X.D == 1, sh[1], sh[0]), expo='e')
    A['T_ppp'], _ = talent(X, 'ppp', W0, 20, prior_pos['ppp'][1]); A['P_ppp'] = A['T_ppp'] * Epp
    cf = X['car_fpg6'].values; cfm = posmean(X, tr, cf); A['Ped'] = np.where(np.isfinite(cf), cf / cfm - 1, 0)
    A['Eli'] = np.minimum(X['n_elite'].fillna(0).values, 5)
    info['aux'] = dict(sh=sh, cfm=(np.nanmean(cf[tr & (X.D == 0).values]), np.nanmean(cf[tr & (X.D == 1).values])), prior_pos={c: prior_pos[c][0] for c in ST})
    out = {}; keep = {}
    for c in ST:
        y = X['y_' + c].values; pri, prior = prior_pos[c]; best = None
        for wts in WGRID:
            for K in KST[c]:
                T, _ = talent(X, c, wts, K, prior); F = build(X, c, T, A, prior)
                b = wls(F[fit0], y[fit0], w[fit0], LAM); e = mae(y[val], pred(b, F[val]), w[val])
                if best is None or e < best[0]: best = (e, wts, K)
        _, wts, K = best
        T, n = talent(X, c, wts, K, prior); F = build(X, c, T, A, prior)
        b = wls(F[tr], y[tr], w[tr], LAM)
        out[c] = np.clip(pred(b, F[te]), 0, None)
        info[c] = dict(wts=wts, K=K, beta=b, names=['const'] + [LABEL[k] for k in TERMS[c]], keys=TERMS[c], prior=pri)
        keep['T_' + c] = T[te]; keep['F_' + c] = list(F[te])
    R = X.loc[te, ['season', 'pid', 'gp']].copy()
    for c in ST: R['pred_' + c] = out[c]
    for k, v in keep.items(): R[k] = v
    for k in ['E', 'Epp', 'Q', 'N', 'Vol', 'Fin', 'Cr', 'Ped', 'Eli']: R['I_' + k] = A[k][te]
    os.makedirs(f'{OUT}/{var}', exist_ok=True)
    R.to_pickle(f'{OUT}/{var}/{s}.pkl'); pd.to_pickle(info, f'{OUT}/{var}/info_{s}.pkl')
    print(s, {c: (info[c]['wts'][1:], info[c]['K']) for c in ST}, flush=True)


if __name__ == '__main__':
    var = sys.argv[1]
    for s in [int(a) for a in sys.argv[2:]]: run(s, var)
