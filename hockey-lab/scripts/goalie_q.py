"""G5 + qualité des gardiens (MoneyPuck match par match). Validation chronologique stricte 2016-17 à 2025-26.
G0 = G5 (G4-2) · G1 = + GSAx/60 · G2 = + xGA/60, part des tirs dangereux, xGA/60 de l'équipe · G3 = tout.
Les indicateurs entrent dans le modèle de départs ET dans une correction des FP par départ (ridge, apprise sur les saisons passées)."""
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
src = open('/home/claude/scripts/goalie_testA.py').read(); exec(src[:src.index('V = {')])
M = pd.read_pickle('/home/claude/lab/mpg_games.pkl').drop_duplicates(['playerId', 'gameId', 'situation'])
A = M[M.situation == 'all']; P = M[M.situation == '4on5']
q = A.groupby(['playerId', 'season']).agg(t=('icetime', 'sum'), xg=('xGoals', 'sum'), g=('goals', 'sum'), ua=('unblocked_shot_attempts', 'sum'), hd=('highDangerShots', 'sum'),
                                          hdx=('highDangerxGoals', 'sum'), hdg=('highDangerGoals', 'sum'), team=('playerTeam', 'last')).reset_index()
q = q.merge(P.groupby(['playerId', 'season']).agg(pt=('icetime', 'sum'), pxg=('xGoals', 'sum'), pg=('goals', 'sum')).reset_index(), on=['playerId', 'season'], how='left')
q['gsax60'] = (q.xg - q.g) / q.t * 3600; q['xga60'] = q.xg / q.t * 3600; q['hdsh'] = q.hd / q.ua; q['hdgsax60'] = (q.hdx - q.hdg) / q.t * 3600
q['pk_gsax60'] = (q.pxg - q.pg) / q.pt.where(q.pt > 600) * 3600
q.loc[q.t < 600 * 60, ['gsax60', 'xga60', 'hdsh', 'hdgsax60', 'pk_gsax60']] = np.nan      # moins de 10 matchs complets : trop bruité
tq = A.groupby(['playerTeam', 'season']).agg(t=('icetime', 'sum'), xg=('xGoals', 'sum')).reset_index(); tq['team_xga60'] = tq.xg / tq.t * 3600
for k in (1, 2, 3):
    z = q[['playerId', 'season', 'gsax60', 'xga60', 'hdsh', 'hdgsax60', 'pk_gsax60', 't']].copy(); z['season'] += k
    z.columns = ['gid', 'season'] + ['gsax60_%d'%k,'xga60_%d'%k,'hdsh%d'%k,'hdgsax60_%d'%k,'pk_gsax60_%d'%k,'qt%d'%k]; X = X.merge(z, on=['gid', 'season'], how='left')
z = tq[['playerTeam', 'season', 'team_xga60']].copy(); z['season'] += 1; X = X.merge(z.rename(columns={'playerTeam': 'team'}), on=['team', 'season'], how='left')
ww = np.array([1, .5, .25])
num = sum(X[f'gsax60_{k}'].fillna(0) * X[f'qt{k}'].fillna(0) * wk for k, wk in zip((1, 2, 3), ww)); den = sum(X[f'qt{k}'].fillna(0) * wk for k, wk in zip((1, 2, 3), ww))
X['gsax_w'] = num / (den + 20 * 3600)              # moyenne pondérée, ramenée vers 0 (20 matchs fictifs)
X['gsax_rel'] = X.gsax60_1 - X.groupby(['season', 'team']).gsax60_1.transform('mean')
FEAT5 = FEAT + ['heir', 'heir2', 'car_rank', 'car_share', 'sv_rel']
Q1 = ['gsax_w', 'gsax60_1', 'gsax60_2', 'gsax_rel']; Q2 = ['xga60_1', 'hdsh1', 'team_xga60', 'hdgsax60_1', 'pk_gsax60_1']
V = {'G0': [], 'G1': Q1, 'G2': Q2, 'G3': Q1 + Q2}
X['fps_act'] = X.fp / X.gs.where(X.gs > 0)
out = []
for s in range(2017, 2026):
    tr = X[(X.season < s) & (X.season != 2012)].copy(); te = X[X.season == s].copy()
    def fpsbase(d, tt, ss):
        lg = tt[tt.season >= ss - 3].fp.sum() / tt[tt.season >= ss - 3].gs.sum()
        a = sum(d[f'fps{k}'].fillna(0) * d[f'n{k}'] * wk for k, wk in zip((1, 2, 3), w)); b = sum(d[f'n{k}'] * wk for k, wk in zip((1, 2, 3), w))
        return (a + 25 * lg) / (b + 25)
    te['fps_p'] = fpsbase(te, tr, s)
    # base FP/départ des saisons d'entraînement, calculée comme on l'aurait fait à l'époque (ligue des 3 saisons d'avant chacune)
    tr['fps_p'] = np.concatenate([fpsbase(tr[tr.season == t], X[X.season < t]) for t in sorted(tr.season.unique())]) if False else np.nan
    for t in tr.season.unique():
        mk = tr.season == t; tr.loc[mk, 'fps_p'] = fpsbase(tr[mk], X[X.season < t], t).values
    for v, qs in V.items():
        fs = FEAT5 + qs
        m = HGB(max_iter=300, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=30, random_state=0); m.fit(tr[fs], tr.gs / tr.G)
        p = np.clip(m.predict(te[fs]), 0, 1) * te.G; tot = te.assign(p=p).groupby('team').p.transform('sum')
        te['st_' + v] = np.clip(p * te.G * .97 / tot, 0, te.G)
        if qs:
            tt = tr[(tr.gs >= 10) & (tr.season >= 2016)]
            r = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=30))
            r.fit(tt[['fps_p'] + qs], tt.fps_act - tt.fps_p, ridge__sample_weight=tt.gs); te['fps_' + v] = te.fps_p + r.predict(te[['fps_p'] + qs])
        else: te['fps_' + v] = te.fps_p
        te['fp_' + v] = te['st_' + v] * te['fps_' + v]
    out.append(te)
R = pd.concat(out, ignore_index=True); R.to_pickle('/home/claude/lab/goalie_q.pkl')
VS = list(V); g = R[R.gs >= 10]
print('gardiens-saisons :', len(R), '· avec 10 départs et plus (jugés sur FP/départ) :', len(g))
print(f'\n{"":30s}' + ''.join(f'{v:>9s}' for v in VS))
print(f'{"départs (MAE)":30s}' + ''.join(f'{(R["st_"+v]-R.gs).abs().mean():9.2f}' for v in VS))
print(f'{"FP par départ (MAE pond.)":30s}' + ''.join(f'{np.average((g["fps_"+v]-g.fps_act).abs(), weights=g.gs):9.3f}' for v in VS))
print(f'{"FP totaux (MAE)":30s}' + ''.join(f'{(R["fp_"+v]-R.fp).abs().mean():9.2f}' for v in VS))
print(f'{"FP totaux, gardiens 25+ dép.":30s}' + ''.join(f'{(R[R.gs>=25]["fp_"+v]-R[R.gs>=25].fp).abs().mean():9.2f}' for v in VS))
print('\nPar saison, FP totaux :'); [print(f'  {s}  ' + ''.join(f'{(d["fp_"+v]-d.fp).abs().mean():9.2f}' for v in VS)) for s, d in R.groupby('season')]
for v in VS[1:]:
    print(f'{v} bat G0 : FP totaux {sum((d["fp_"+v]-d.fp).abs().mean() < (d.fp_G0-d.fp).abs().mean() for _, d in R.groupby("season"))}/9 · '
          f'FP/départ {sum(np.average((d["fps_"+v]-d.fps_act).abs(), weights=d.gs) < np.average((d.fps_G0-d.fps_act).abs(), weights=d.gs) for _, d in g.groupby("season"))}/9')
rng = np.random.default_rng(0); seas = R.season.unique()
for v in VS[1:]:
    e = (R['fp_' + v] - R.fp).abs() - (R.fp_G0 - R.fp).abs()
    bs = [np.concatenate([e[R.season == s].values for s in rng.choice(seas, len(seas))]).mean() for _ in range(1000)]
    bp = [e.groupby(R.gid).sum().sample(frac=1, replace=True, random_state=i).sum() / len(R) for i in range(1000)]
    print(f'  {v} − G0 (FP totaux) : {e.mean():+.2f}  IC saisons [{np.percentile(bs,2.5):+.2f} ; {np.percentile(bs,97.5):+.2f}] · IC gardiens [{np.percentile(bp,2.5):+.2f} ; {np.percentile(bp,97.5):+.2f}]')
# la question piège : la valeur du GSAx tient-elle quand le gardien change d'équipe ?
mv = R[(R.team_ly.notna()) & (R.team_ly != R.team) & (R.gs >= 10)]
print(f'\nGardiens qui ont changé d\'équipe (n={len(mv)}) — FP/départ MAE :', ' · '.join(f'{v} {np.average((mv["fps_"+v]-mv.fps_act).abs(), weights=mv.gs):.3f}' for v in VS))
print('corr. GSAx/60 an passé → GSAx/60 cette saison, même équipe vs nouvelle équipe :')
q2 = q.merge(q[['playerId', 'season', 'gsax60', 'team']].assign(season=lambda d: d.season + 1), on=['playerId', 'season'], suffixes=('', '_ly')).dropna(subset=['gsax60', 'gsax60_ly'])
for lab, d in [('même équipe', q2[q2.team == q2.team_ly]), ('nouvelle équipe', q2[q2.team != q2.team_ly])]: print(f'  {lab}: {d.gsax60.corr(d.gsax60_ly):.3f} (n={len(d)})')
print('  xGA/60 (défense) an passé → cette saison :', f'{q2.merge(q[["playerId","season","xga60"]].assign(season=lambda d: d.season+1), on=["playerId","season"], suffixes=("","_l")).pipe(lambda d: d.xga60.corr(d.xga60_l)):.3f}')
