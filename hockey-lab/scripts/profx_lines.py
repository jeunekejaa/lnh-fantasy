"""Professeur Xavier + présences (coéquipiers réels), validation chronologique stricte. Référence : X0 fidèle à l'app (mélange xG des buts + chance sur la glace).
TC témoin (recalibration) · T1 + stabilité et temps partagé avec les meilleurs · T2 + qualité des coéquipiers (base d'avant-saison) · T3 tout. Correction ridge."""
import numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingRegressor as H
exec(open('profx_xg_app.py').read().split("print('situations avec xG")[0])
D = pd.read_pickle('/home/claude/lab/shift_games.pkl')
Sg = sk[['pid', 'season', 'gameId', 'gameDate', 'team']].merge(D.drop(columns=['season', 'team']), on=['pid', 'gameId'], how='left').sort_values(['pid', 'season', 'gameDate'])
Sg['k'] = Sg.groupby(['pid', 'season']).cumcount() + 1
rows = []
for (s, p), d in Sg[Sg.season >= 2016].groupby(['season', 'pid']):
    N = len(d); a = d[['sh_ev', 'qn_ev', 'sh_pp', 'qn_pp', 'sh_top2']].fillna(0).values; c = np.vstack([np.zeros(5), np.cumsum(a, 0)])
    hh = d.hhi.values; m1 = d.mate1.fillna(0).values
    full = dict(q_ev_full=c[-1, 1] / c[-1, 0] if c[-1, 0] else np.nan, top2_full=c[-1, 4] / c[-1, 0] if c[-1, 0] else np.nan, team_last=d.team.values[-1])
    rows.append(dict(season=s, pid=p, n=-1, **full))
    for n in CK:
        if N - n < 10: continue
        sn = c[n]; l = c[n] - c[max(0, n - 10)]; mm = pd.Series(m1[:n][m1[:n] > 0])
        mode = mm.mode().iloc[0] if len(mm) else 0
        rows.append(dict(season=s, pid=p, n=n, q_ev=sn[1] / sn[0] if sn[0] else np.nan, q_pp=sn[3] / sn[2] if sn[2] > 60 else np.nan,
                         q_ev_l10=l[1] / l[0] if l[0] else np.nan, top2=sn[4] / sn[0] if sn[0] else np.nan, top2_l10=l[4] / l[0] if l[0] else np.nan,
                         hhi=np.nanmean(hh[:n]) if np.isfinite(hh[:n]).any() else np.nan, mate_stab=(mm == mode).mean() if len(mm) else np.nan,
                         mate_new5=(m1[max(0, n - 5):n] != mode).mean() if mode else np.nan, team_now=d.team.values[n - 1]))
F = pd.DataFrame(rows)
LYF = F[F.n == -1][['season', 'pid', 'q_ev_full', 'top2_full', 'team_last']].copy(); LYF['season'] += 1
F = F[F.n > 0].drop(columns=['q_ev_full', 'top2_full', 'team_last'])
O = O.merge(F, on=['season', 'pid', 'n'], how='left').merge(LYF, on=['season', 'pid'], how='left')
O['dq_l10'] = O.q_ev_l10 - O.q_ev; O['dq_ly'] = O.q_ev - O.q_ev_full; O['dtop2_l10'] = O.top2_l10 - O.top2; O['dtop2_ly'] = O.top2 - O.top2_full
O['own_vs_mates'] = O.base_fp - O.q_ev; O['newteam'] = ((O.team_last.notna()) & (O.team_last != O.team_now)).astype(int)
print('situations avec présences :', O.q_ev.notna().mean().round(4), flush=True)
T1 = ['top2', 'top2_l10', 'dtop2_l10', 'dtop2_ly', 'hhi', 'mate_stab', 'mate_new5']
T2 = ['q_ev', 'q_pp', 'q_ev_l10', 'dq_l10', 'dq_ly', 'own_vs_mates']
VAR = {'TC': CTX, 'T1': CTX + T1, 'T2': CTX + T2, 'T3': CTX + T1 + T2}
def mk(d, cols):
    X = d[cols].copy(); w = 1 / np.sqrt(d.n)
    for c in cols:
        if c not in ('n', 'F'): X[c + '_x'] = d[c] * w
    return X
out = []
for s in range(2018, 2026):
    tr = O[O.season < s]; te = O[O.season == s].copy()
    for X, cols in VAR.items():
        m = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50)); m.fit(mk(tr, cols), tr.r_fp - tr.X0, ridge__sample_weight=tr.m)
        te[X] = te.X0 + m.predict(mk(te, cols))
        h = H(max_depth=3, learning_rate=.04, max_iter=250, min_samples_leaf=300, l2_regularization=5.0, random_state=0); h.fit(tr[cols], tr.r_fp - tr.X0, sample_weight=tr.m)
        te['h' + X] = te.X0 + h.predict(te[cols])
    out.append(te); print(s, flush=True)
R = pd.concat(out).reset_index(drop=True); R.to_pickle('/home/claude/lab/profx_lines.pkl')
XS = ['X0', 'TC', 'T1', 'T2', 'T3']
for X in XS + ['hTC', 'hT1', 'hT2', 'hT3']: R['e_' + X] = (R[X] - R.r_fp).abs() * R.m
mae = lambda d, X: d['e_' + X].mean()
print('\n=== Erreur moyenne, FP totaux du reste de la saison ===\n' + f'{"":14s}' + ''.join(f'{X:>8s}' for X in XS))
for n, d in R.groupby('n'): print(f'{n:3d} matchs     ' + ''.join(f'{mae(d, X):8.2f}' for X in XS))
print(f'{"tous":14s}' + ''.join(f'{mae(R, X):8.2f}' for X in XS)); print(f'{"arbres":14s}{"":8s}' + ''.join(f'{mae(R, "h"+X):8.2f}' for X in XS[1:]))
print('\nPar saison :'); [print(f'  {s}  ' + ''.join(f'{mae(d, X):8.2f}' for X in XS)) for s, d in R.groupby('season')]
q = lambda c, p: R[c].quantile(p)
print('\nSous-groupes :')
for lab, m in [('nouvelle équipe', R.newteam == 1), ('trio changé (compagnon principal ≠ habituel, 3 des 5 derniers)', R.mate_new5 >= .6),
               ('coéquipiers bien meilleurs que l\'an passé (≥ 90e)', R.dq_ly >= q('dq_ly', .9)), ('coéquipiers bien moins bons (≤ 10e)', R.dq_ly <= q('dq_ly', .1)),
               ('promu sur 10 matchs (≥ 90e)', R.dq_l10 >= q('dq_l10', .9)), ('rétrogradé sur 10 matchs (≤ 10e)', R.dq_l10 <= q('dq_l10', .1))]:
    x = R[m]; print(f'  {lab:62s}' + ''.join(f'{mae(x, X):8.2f}' for X in XS) + f'  n={len(x)}')
rng = np.random.default_rng(0); print('\nRééchantillonnage, IC 95 % :')
for by in ['pid', 'season']:
    grp = {k: g.index.values for k, g in R.groupby(by)}; keys = list(grp)
    for A_, B_ in [('T1', 'TC'), ('T2', 'TC'), ('T3', 'TC'), ('T3', 'X0')]:
        ea, eb = R['e_' + A_].values, R['e_' + B_].values
        dd = [(lambda ii: ea[ii].mean() - eb[ii].mean())(np.concatenate([grp[keys[i]] for i in rng.choice(len(keys), len(keys))])) for _ in range(1000)]
        print(f'  {by:6s} {A_} − {B_} : {ea.mean() - eb.mean():+.2f} [{np.percentile(dd, 2.5):+.2f} ; {np.percentile(dd, 97.5):+.2f}] · saisons gagnées {sum(mae(d, A_) < mae(d, B_) for _, d in R.groupby("season"))}/8')
