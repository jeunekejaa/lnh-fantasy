"""Professeur Xavier + xG MoneyPuck match par match, validation chronologique stricte (mêmes situations et même X0 que profx_signals).
XC témoin · X1 temps de jeu · XGi xG individuels · XGo xG sur la glace · XG les deux · X1G temps de jeu + xG. Correction linéaire (ridge) ; vérification par arbres."""
import numpy as np, pandas as pd, sys
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingRegressor as H
exec(open('profx_signals.py').read().split("print('situations")[0])
W = pd.read_pickle('/home/claude/lab/mp_games.pkl')
S = sk[['pid', 'season', 'gameId', 'gameDate', 'g', 'toi']].merge(W.drop(columns='season'), on=['pid', 'gameId'], how='left').sort_values(['pid', 'season', 'gameDate'])
S = S.fillna({c: 0 for c in S.columns if '__' in c})
S['k'] = S.groupby(['pid', 'season']).cumcount() + 1
A = {'ixg': 'I_F_xGoals__all', 'oxf': 'OnIce_F_xGoals__all', 'oxa': 'OnIce_F_xGoals__all', 'oxa': 'OnIce_A_xGoals__all', 'ogf': 'OnIce_F_goals__all',
     'x5f': 'OnIce_F_xGoals__5on5', 'x5a': 'OnIce_A_xGoals__5on5', 'ppf': 'OnIce_F_xGoals__5on4', 'ppt': 'icetime__5on4', 'off': 'OffIce_F_xGoals__all'}
for k, c in A.items(): S['c_' + k] = S.groupby(['pid', 'season'])[c].cumsum()
S['c_g'] = S.groupby(['pid', 'season'])['g'].cumsum(); S['c_t'] = S.groupby(['pid', 'season'])['toi'].cumsum()
def feats(d):
    n = d.k
    return pd.DataFrame({'pid': d.pid, 'season': d.season, 'n': n,
        'ixg60': d.c_ixg / d.c_t * 60, 'ixg_pg': d.c_ixg / n, 'fin': (d.c_g - d.c_ixg) / n,
        'oxf60': d.c_oxf / d.c_t * 60, 'oxa60': d.c_oxa / d.c_t * 60, 'xgp5': d.c_x5f / (d.c_x5f + d.c_x5a).replace(0, np.nan),
        'oluck': (d.c_ogf - d.c_oxf) / n, 'xgsh': d.c_oxf / (d.c_oxf + d.c_off).replace(0, np.nan),
        'ppxf60': (d.c_ppf / (d.c_ppt / 60)).where(d.c_ppt > 60)})
XF = feats(S[S.k.isin(CK)])
ly = S.groupby(['pid', 'season']).last().reset_index(); ly = ly[ly.k >= 20]; LYX = feats(ly)[['pid', 'season', 'ixg60', 'oxf60', 'xgsh']]
LYX.columns = ['pid', 'season', 'ixg60_ly', 'oxf60_ly', 'xgsh_ly']; LYX['season'] += 1
O = O.merge(XF, on=['pid', 'season', 'n'], how='left').merge(LYX, on=['pid', 'season'], how='left')
O['d_ixg60'] = O.ixg60 - O.ixg60_ly; O['d_oxf60'] = O.oxf60 - O.oxf60_ly; O['d_xgsh'] = O.xgsh - O.xgsh_ly

# X0 fidèle à l'app : buts = moitié réels, moitié xG ; passes et pts AN × chance sur la glace (moitié de l'écart, bornée 0,8–1,25, xG sur la glace ≥ 6)
cx = O.ixg_pg * O.n; cof = O.oxf60 * O.toi_n * O.n / 60; cog = O.oluck * O.n + cof
gobs = 0.5 * O.o_g + 0.5 * cx
f = (1 + 0.5 * (cof / cog.replace(0, np.nan) - 1)).clip(.8, 1.25).where((cog > 0) & (cof >= 6)).fillna(1.0)
role = ((O.toi_n / O.toi_ly).clip(.6, 1.6) ** 0.5).fillna(1.0)
O['X0_g'] = (20 * O.b_g * role + gobs) / (20 + O.n)
O['X0_a'] = (50 * O.b_a * role + O.o_a * f) / (50 + O.n)
O['X0_ppp'] = (50 * O.b_ppp + O.o_ppp * f) / (50 + O.n)
O['X0_shp'] = (5 * O.b_shp + O.o_shp) / (5 + O.n)
O['X0'] = sum(SC[c] * O['X0_' + c] for c in ST)
print('situations avec xG :', O.ixg60.notna().mean().round(4), flush=True)
XGI = ['ixg60', 'ixg_pg', 'fin', 'd_ixg60']; XGO = ['oxf60', 'oxa60', 'xgp5', 'oluck', 'xgsh', 'ppxf60', 'd_oxf60', 'd_xgsh']
T1 = FAM['temps de jeu']
VAR = {'XC': CTX, 'X1': CTX + T1, 'XGi': CTX + XGI, 'XGo': CTX + XGO, 'XG': CTX + XGI + XGO, 'X1G': CTX + T1 + XGI + XGO}
def mk(d, cols):
    D = d[cols].copy(); w = 1 / np.sqrt(d.n)
    for c in cols:
        if c not in ('n', 'F'): D[c + '_x'] = d[c] * w
    return D
out = []
for s in range(2018, 2026):
    tr = O[O.season < s]; te = O[O.season == s].copy()
    for X, cols in VAR.items():
        m = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50))
        m.fit(mk(tr, cols), tr.r_fp - tr.X0, ridge__sample_weight=tr.m); te[X] = te.X0 + m.predict(mk(te, cols))
        h = H(max_depth=3, learning_rate=.04, max_iter=250, min_samples_leaf=300, l2_regularization=5.0, random_state=0)
        h.fit(tr[cols], tr.r_fp - tr.X0, sample_weight=tr.m); te['h' + X] = te.X0 + h.predict(te[cols])
    out.append(te); print(s, flush=True)
R = pd.concat(out).reset_index(drop=True); R.to_pickle('/home/claude/lab/profx_xg_app.pkl')
