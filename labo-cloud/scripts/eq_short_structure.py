# Équation « forme du hockey » (multiplicative) — labo eq_short/structure
# pred_stat = minutes × taux/60 régressé × âge ; buts = tirs × %tir régressé ; PPP = part d'AN × taux par part
import pandas as pd, numpy as np, json, sys, time
from scipy.optimize import minimize
OUT = 'lab/eq_short/structure'
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
D0 = pd.read_pickle('lab/eq_cache/D.pkl')
# cibles auxiliaires (minutes et part d'AN de la saison s) = toi1/pp1 de la ligne s+1 (connues seulement après s -> servent au fit sur season<s uniquement)
N = D0[['season', 'pid', 'gp1', 'toi1', 'pp1']].copy(); N['season'] -= 1
N = N.rename(columns={'gp1': 'gpn', 'toi1': 'y_toi', 'pp1': 'y_pp'})
D0 = D0.merge(N, on=['season', 'pid'], how='left')
bad = D0.gpn != D0.gp; D0.loc[bad, ['y_toi', 'y_pp']] = np.nan


def arrays(D):
    A = {}
    for j in (1, 2, 3):
        gp = D[f'gp{j}'].fillna(0).values.astype(float)
        A[f'gp{j}'] = gp
        A[f'm{j}'] = gp * D[f'toi{j}'].fillna(0).values            # minutes jouées
        A[f'ppm{j}'] = gp * D[f'pp{j}'].fillna(0).values            # matchs × part d'AN
        A[f'toi{j}'] = D[f'toi{j}'].fillna(0).values
        A[f'pp{j}'] = D[f'pp{j}'].fillna(0).values
        for c in ST: A[f'{c}{j}'] = gp * D[f'{c}{j}'].fillna(0).values   # totaux
    A['Dm'] = D.D.values.astype(float); A['age'] = D.age.values.astype(float)
    xp = D.xp1.values; A['hasxp'] = (~np.isnan(xp)).astype(float); A['xp'] = np.nan_to_num(xp, nan=0.0)
    A['nhl'] = ((A['gp1'] + A['gp2'] + A['gp3']) > 0).astype(float)
    A['net_toi'] = D.net_toi.fillna(0).values; A['net_pp'] = D.net_pp.fillna(0).values
    A['dep_toi'] = D.dep_toi.fillna(0).values; A['dep_pp'] = D.dep_pp.fillna(0).values
    A['r_toi'] = D.r_toi.fillna(12).values; A['r_pp'] = D.r_pp.fillna(25).values
    return A


def wsum(A, key, w2, w3): return A[key + '1'] + w2 * A[key + '2'] + w3 * A[key + '3']


def age_f(age, peak, s_up, s_dn):
    return np.clip(1 + s_up * (np.minimum(age, peak) - peak) + s_dn * (np.maximum(age, peak) - peak), 0.3, 1.8)


# ---------------- morceaux ----------------
def minutes(A, p):
    # p: w2,w3,K,refF,refD,peak,up,dn,c_net,c_rk ; recrue: rkF,rkD
    w2, w3, K, rF, rD, pk, up, dn, cn, crk, rkF, rkD = p
    ref = np.where(A['Dm'] == 1, rD, rF)
    num = wsum(A, 'm', w2, w3); den = wsum(A, 'gp', w2, w3)
    T = (K * ref + num) / (K + den) * age_f(A['age'], pk, up, dn) + cn * A['net_toi'] / 10 + crk * (A['r_toi'] - 12)
    Trk = np.where(A['Dm'] == 1, rkD, rkF)
    return np.where(A['nhl'] == 1, T, Trk)


def ppshare(A, p):
    w2, w3, K, rF, rD, pk, up, dn, cn, crk, rkF, rkD, cx = p
    ref = np.where(A['Dm'] == 1, rD, rF)
    num = wsum(A, 'ppm', w2, w3); den = wsum(A, 'gp', w2, w3)
    P = (K * ref + num) / (K + den) * age_f(A['age'], pk, up, dn) + cn * A['net_pp'] / 10 + crk * (A['r_pp'] - 15)
    Prk = np.where(A['Dm'] == 1, rkD, rkF) + cx * A['hasxp'] * (A['xp'] - .25)
    return np.clip(np.where(A['nhl'] == 1, P, Prk), 0, 1)


def rate_pred(A, c, p, T, P=None, sog_hat=None):
    """retourne la prédiction par match de la stat c"""
    if c == 'g':   # buts = tirs prédits × %tir régressé
        w2, w3, K, rF, rD, bx, pk, up, dn = p
        ref = np.where(A['Dm'] == 1, rD, rF) * (1 + bx * A['hasxp'] * (A['xp'] - .25) / .25)
        num = wsum(A, 'g', w2, w3); den = wsum(A, 'sog', w2, w3)
        sh = (K * ref + num) / (K + den)
        return sog_hat * sh * age_f(A['age'], pk, up, dn)
    if c == 'ppp':  # PPP = part d'AN × PPP par (match × part d'AN)
        w2, w3, K, rF, rD, bx, pk, up, dn, b0 = p
        ref = np.where(A['Dm'] == 1, rD, rF) * (1 + bx * A['hasxp'] * (A['xp'] - .25) / .25)
        num = wsum(A, 'ppp', w2, w3); den = wsum(A, 'ppm', w2, w3)
        return P * (K * ref + num) / (K + den) * age_f(A['age'], pk, up, dn) + b0 * T / 60
    # autres : minutes × taux par 60 régressé
    w2, w3, K, rF, rD, bx, pk, up, dn = p
    ref = np.where(A['Dm'] == 1, rD, rF) * (1 + bx * A['hasxp'] * (A['xp'] - .25) / .25)   # par 60
    num = wsum(A, c, w2, w3) * 60; den = wsum(A, 'm', w2, w3)
    return T / 60 * (K * ref + num) / (K + den) * age_f(A['age'], pk, up, dn)


# ---------------- ajustement ----------------
P0 = dict(
    toi=[.6, .35, 10, 12, 16, 27, .0, .01, 0, 0, 12, 16],
    pp=[.6, .35, 10, .1, .1, 27, 0, .01, 0, 0, .1, .1, 0],
    sog=[.6, .35, 300, 7, 5, 0, 27, 0, .01], hit=[.6, .35, 300, 5, 4, 0, 27, 0, .01],
    blk=[.6, .35, 300, 1.5, 4, 0, 27, 0, .01], a=[.6, .35, 300, 1, .8, 0, 27, 0, .01],
    shp=[.6, .35, 1000, .03, .02, 0, 27, 0, .0], g=[.6, .35, 50, .1, .05, 0, 27, 0, .01],
    ppp=[.6, .35, 5, .5, .4, 0, 27, 0, .01, 0])
BW = (0, 1.5); BA = (22, 33); BS = (-.1, .1)
BND = dict(toi=[BW, BW, (0, 500), (5, 25), (5, 30), BA, BS, BS, (-3, 3), (-1, 1), (5, 25), (5, 30)],
           pp=[BW, BW, (0, 500), (0, 1), (0, 1), BA, BS, BS, (-1, 1), (-.1, .1), (0, 1), (0, 1), (-3, 3)])
for c in ['sog', 'hit', 'blk', 'a', 'shp', 'g']:
    BND[c] = [BW, BW, (0, 1e5), (0, 50), (0, 50), (-1, 3), BA, BS, BS]
BND['ppp'] = [BW, BW, (0, 500), (0, 5), (0, 5), (-1, 3), BA, BS, BS, (-1, 1)]


def fit(loss_fn, p0, bnd):
    r = minimize(loss_fn, np.array(p0, float), method='L-BFGS-B', bounds=bnd, options=dict(maxiter=400))
    return r.x


def wmse(pred, y, w): return np.average((pred - y) ** 2, weights=w)


def train(Dtr):
    A = arrays(Dtr); w = Dtr.gp.values.astype(float); PAR = {}
    m = ~np.isnan(Dtr.y_toi.values); At = {k: v[m] for k, v in A.items()}
    PAR['toi'] = fit(lambda p: wmse(minutes(At, p), Dtr.y_toi.values[m], w[m]), P0['toi'], BND['toi'])
    m2 = ~np.isnan(Dtr.y_pp.values); Ap = {k: v[m2] for k, v in A.items()}
    PAR['pp'] = fit(lambda p: wmse(ppshare(Ap, p), Dtr.y_pp.values[m2], w[m2]), P0['pp'], BND['pp'])
    T = minutes(A, PAR['toi']); P = ppshare(A, PAR['pp'])
    for c in ['sog', 'hit', 'blk', 'a', 'shp']:
        y = Dtr['y_' + c].values; sc = 1 / np.average(y ** 2, weights=w)
        PAR[c] = fit(lambda p: sc * wmse(rate_pred(A, c, p, T), y, w), P0[c], BND[c])
    S = rate_pred(A, 'sog', PAR['sog'], T)
    y = Dtr.y_g.values; sc = 1 / np.average(y ** 2, weights=w)
    PAR['g'] = fit(lambda p: sc * wmse(rate_pred(A, 'g', p, T, sog_hat=S), y, w), P0['g'], BND['g'])
    y = Dtr.y_ppp.values; sc = 1 / np.average(y ** 2, weights=w)
    PAR['ppp'] = fit(lambda p: sc * wmse(rate_pred(A, 'ppp', p, T, P=P), y, w), P0['ppp'], BND['ppp'])
    return PAR


def predict(Dte, PAR):
    A = arrays(Dte); T = minutes(A, PAR['toi']); P = ppshare(A, PAR['pp'])
    out = pd.DataFrame({'season': Dte.season.values, 'pid': Dte.pid.values, 'T_hat': T, 'P_hat': P})
    for c in ['sog', 'hit', 'blk', 'a', 'shp']: out['pred_' + c] = rate_pred(A, c, PAR[c], T)
    out['pred_g'] = rate_pred(A, 'g', PAR['g'], T, sog_hat=out.pred_sog.values)
    out['pred_ppp'] = rate_pred(A, 'ppp', PAR['ppp'], T, P=P)
    out['pred_fp'] = sum(SC[c] * out['pred_' + c] for c in ST)
    return out


if __name__ == '__main__':
    seasons = [int(a) for a in sys.argv[1:]] or list(range(2016, 2027))
    for s in seasons:
        t = time.time()
        L = pd.read_pickle(f'lab/eq_cache/lg_{s}.pkl')
        D = pd.concat([D0, L], axis=1)
        tr = D[(D.season < s) & (D.gp >= 20)]
        PAR = train(tr)
        te = D[D.season == s]
        pr = predict(te, PAR)
        pr.to_pickle(f'{OUT}/pred_{s}.pkl')
        json.dump({k: list(map(float, v)) for k, v in PAR.items()}, open(f'{OUT}/params_{s}.json', 'w'), indent=1)
        print(s, round(time.time() - t, 1), 's', flush=True)
