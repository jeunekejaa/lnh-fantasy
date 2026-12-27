"""Professeur Xavier — combinaison de signaux de performance, validation chronologique stricte.
X0  = Xavier façon app : base v6 × facteur de rôle (glace ÷ glace l'an passé)^0,5 sur B, A, tirs, MEÉ, TB ; k de l'app (B20 A50 AN50 DN50 tirs5 MEÉ12 TB50).
XC  = X0 + correction apprise sur le contexte seul (X0, base, FP/match observés, n) — témoin : mesure ce qu'une simple recalibration apporte.
X1  = XC + temps de jeu (glace, tendance 10 matchs, écart à l'an passé, glace AN)
X2  = XC + volume (tirs/60, tentatives/60, écart à l'an passé)
X3  = XC + parts d'équipe (part des tirs, part des tentatives, part du temps AN)
X4  = XC + toutes les familles
Correction : gradient boosting très régularisé sur le résidu de FP/match du reste de la saison, pondéré par les matchs restants,
entraîné uniquement sur les saisons précédant la saison jugée. Saisons jugées 2018-19 à 2025-26. Critère : FP totaux du reste de la saison."""
import numpy as np, pandas as pd, sys
from sklearn.ensemble import HistGradientBoostingRegressor as H
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
KAPP = dict(g=20, a=50, ppp=50, shp=50, sog=5, hit=12, blk=50)
V = pd.read_pickle('/home/claude/lab/v6_stats.pkl'); V = V[V.season.between(2016, 2025)].copy()
for c in ST: V['b_' + c] = V['s_' + c] * (V['pE'] / V['pC']).clip(.5, 1.5)
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); sk = sk[sk.season.between(2015, 2025)].copy()
sk['toi'] /= 60; sk['pptoi'] /= 60
sk.loc[sk.season.between(2017, 2021), 'att'] = np.nan          # tentatives absentes ces saisons
tm = sk.groupby(['gameId', 'team']).agg(t_sog=('sog', 'sum'), t_att=('att', 'sum')).reset_index()
sk = sk.merge(tm, on=['gameId', 'team']); sk.loc[sk.att.isna(), 't_att'] = np.nan
sk['tpp'] = sk['tpp'] / 60
sk = sk.sort_values(['pid', 'season', 'gameDate'])
LY = sk.groupby(['pid', 'season']).agg(toi_ly=('toi', 'mean'), pp_ly=('pptoi', 'mean'), sog_ly=('sog', 'sum'), att_ly=('att', 'sum'), toisum_ly=('toi', 'sum'),
                                       tsog_ly=('t_sog', 'sum'), n_ly=('toi', 'size')).reset_index()
LY['s60_ly'] = LY.sog_ly / LY.toisum_ly * 60; LY['a60_ly'] = (LY.att_ly / LY.toisum_ly * 60).where(LY.att_ly > 0); LY['shs_ly'] = LY.sog_ly / LY.tsog_ly
LY.loc[LY.n_ly < 20, ['toi_ly', 'pp_ly', 's60_ly', 'a60_ly', 'shs_ly']] = np.nan
LY['season'] += 1
CK = [5, 10, 20, 30, 50]; rows = []
G = sk[sk.season.between(2016, 2025)].merge(V[['season', 'pid']], on=['season', 'pid'])
for (s, p), d in G.groupby(['season', 'pid']):
    v = d[ST].values; N = len(v)
    if N < 15: continue
    cs = np.vstack([np.zeros(len(ST)), np.cumsum(v, 0)])
    X = d[['toi', 'pptoi', 'tpp', 'att', 't_sog', 't_att', 'sog']].values
    cx = np.vstack([np.zeros(7), np.nancumsum(X, 0)])
    for n in CK:
        if N - n < 10: continue
        toi, pp, tpp, att, tsog, tatt, sog = cx[n]
        t10 = (cx[n, 0] - cx[max(0, n - 10), 0]) / min(10, n)
        hasatt = not np.isnan(d['att'].values[:n]).any()
        rows.append([s, p, n, N - n, toi / n, t10, pp / n, pp / max(tpp, 1e-6), sog / toi * 60,
                     (att / toi * 60) if hasatt else np.nan, sog / max(tsog, 1), (att / max(tatt, 1)) if hasatt else np.nan]
                    + list(cs[n]) + list((cs[-1] - cs[n]) / (N - n)))
F = ['toi_n', 'toi_l10', 'pp_n', 'ppsh_n', 's60_n', 'a60_n', 'shs_n', 'ats_n']
O = pd.DataFrame(rows, columns=['season', 'pid', 'n', 'm'] + F + ['o_' + c for c in ST] + ['r_' + c for c in ST])
O = O.merge(V[['season', 'pid', 'grp'] + ['b_' + c for c in ST]], on=['season', 'pid']).merge(LY, on=['pid', 'season'], how='left')
O['r_fp'] = sum(SC[c] * O['r_' + c] for c in ST); O['o_fp'] = sum(SC[c] * O['o_' + c] for c in ST) / O.n
O['base_fp'] = sum(SC[c] * O['b_' + c] for c in ST)
role = ((O.toi_n / O.toi_ly).clip(.6, 1.6) ** 0.5).fillna(1.0)
for c in ST:
    bb = O['b_' + c] * (role if c in ('g', 'a', 'sog', 'hit', 'blk') else 1.0)
    O['X0_' + c] = (KAPP[c] * bb + O['o_' + c]) / (KAPP[c] + O.n)
O['X0'] = sum(SC[c] * O['X0_' + c] for c in ST)
# signaux dérivés
O['d_toi'] = O.toi_n - O.toi_ly; O['tr_toi'] = O.toi_l10 - O.toi_n; O['d_pp'] = O.pp_n - O.pp_ly
O['d_s60'] = O.s60_n - O.s60_ly; O['d_a60'] = O.a60_n - O.a60_ly; O['d_shs'] = O.shs_n - O.shs_ly
O['F'] = (O.grp == 'F').astype(int)
CTX = ['X0', 'base_fp', 'o_fp', 'n', 'F']
FAM = {'temps de jeu': ['toi_n', 'tr_toi', 'd_toi', 'pp_n', 'd_pp'],
       'volume': ['s60_n', 'a60_n', 'd_s60', 'd_a60'],
       "parts d'équipe": ['shs_n', 'ats_n', 'ppsh_n', 'd_shs']}
VAR = {'XC': CTX, 'X1': CTX + FAM['temps de jeu'], 'X2': CTX + FAM['volume'], 'X3': CTX + FAM["parts d'équipe"],
       'X4': CTX + sum(FAM.values(), [])}
print('situations :', len(O), '· joueurs-saisons :', len(O[['season', 'pid']].drop_duplicates()), flush=True)
TEST = list(range(2018, 2026)); out = []
for s in TEST:
    tr = O[O.season < s]; te = O[O.season == s].copy()
    for X, cols in VAR.items():
        mdl = H(max_depth=3, learning_rate=.04, max_iter=250, min_samples_leaf=300, l2_regularization=5.0, random_state=0)
        mdl.fit(tr[cols], tr.r_fp - tr.X0, sample_weight=tr.m)
        te[X] = te.X0 + mdl.predict(te[cols])
    out.append(te); print(s, 'ok', flush=True)
R = pd.concat(out).reset_index(drop=True); R.to_pickle('/home/claude/lab/profx_signals.pkl')
