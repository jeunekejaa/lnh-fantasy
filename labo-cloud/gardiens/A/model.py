"""Etapes 1-3 : decomposition, modele par depart (equipe, adversaire, fatigue, prob. de victoire), evaluation par depart, reste de saison et semaine.
Chronologique strict : saison test s apprise sur 2013..s-1 ; hyperparametres et choix ridge/LightGBM faits sur s-1 (appris sur < s-1).
Entrees : lab/gardiens_A/departs.pkl (build.py), g10_<s>.pkl (g10_lot.py), revalidation/g6_situations.pkl. Sortie : gardiens/A/model.txt"""
import os, sys, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.preprocessing import StandardScaler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import build as B
L = '/home/claude/lab/'; O = L + 'gardiens_A/'; HERE = os.path.dirname(os.path.abspath(__file__)) + '/'
lines = []
def P(*a): s = ' '.join(map(str, a)); print(s, flush=True); lines.append(s)
D = B.features(pd.read_pickle(O + 'departs.pkl')[['gid', 'season', 'team', 'gameId', 'date', 'fp', 'wins', 'saves', 'goalsAgainst', 'shotsAgainst', 'shutouts', 'otLosses', 'asof']]); D = D[D.season >= 2013].reset_index(drop=True)
TEAM = ['t_xgf', 't_xga', 't_sf', 't_sa', 't_gf', 't_ga', 't_wins']; OPP = [c.replace('t_', 'o_') for c in TEAM]
GAME = ['home', 'b2b', 'three4', 'travel', 'rest', 'o_b2b', 'o_three4', 'o_travel', 'o_rest']
SETS = {'APP seul': ['APP_rel'], '+ % arrets': ['APP_rel', 'g_sv'], '+ equipe': ['APP_rel', 'g_sv'] + TEAM, '+ adversaire': ['APP_rel', 'g_sv'] + TEAM + OPP,
        '+ match/fatigue': ['APP_rel', 'g_sv'] + TEAM + OPP + GAME, '+ niveau ligue': ['APP_rel', 'g_sv'] + TEAM + OPP + GAME + ['lg_dev'],
        '+ p_victoire': ['APP_rel', 'g_sv'] + TEAM + OPP + GAME + ['lg_dev', 'p_win']}
SETS = {'APP + niveau ligue seul': ['APP_rel', 'lg_dev'], **SETS}
FULL = SETS['+ p_victoire']; WIN_X = TEAM + OPP + GAME
def add_pwin(tr, te):
    sc = StandardScaler().fit(tr[WIN_X]); lr = LogisticRegression(C=1.0, max_iter=500).fit(sc.transform(tr[WIN_X]), tr.wins)
    return [lr.predict_proba(sc.transform(x[WIN_X]))[:, 1] for x in (tr, te)]
def fit_pred(tr, te, cols, kind, hp):
    if kind in ('ridge', 'ridge0'):     # ridge0 : sans constante ni centrage -> le niveau reste celui de l'APP (variables relatives a la ligue)
        ic = kind == 'ridge'; sc = StandardScaler(with_mean=ic).fit(tr[cols]); m = Ridge(alpha=hp, fit_intercept=ic).fit(sc.transform(tr[cols]), tr.fp - tr.APP); return te.APP.values + m.predict(sc.transform(te[cols])), m, sc
    m = lgb.LGBMRegressor(n_estimators=hp, learning_rate=.03, num_leaves=7, min_child_samples=200, subsample=.8, subsample_freq=1, colsample_bytree=.8,
                          reg_lambda=10, verbose=-1, n_jobs=1, random_state=0).fit(tr[cols], tr.fp - tr.APP)
    return te.APP.values + m.predict(te[cols]), m, None
CAND = [(k, a) for k in ('ridge', 'ridge0') for a in (1, 100, 3000)] + [('lgbm', n) for n in (150, 400)]
def season_model(s, cols=FULL, choose=True):
    """renvoie fonction de prediction entrainee sur < s ; choix du candidat sur s-1 (appris < s-1)."""
    tr = D[D.season < s].copy()
    if choose:
        a, b = tr[tr.season < s - 1].copy(), tr[tr.season == s - 1].copy(); a['p_win'], b['p_win'] = add_pwin(a, b)
        sc_ = {c: np.mean((fit_pred(a, b, cols, *c)[0] - b.fp) ** 2) for c in CAND}; best = min(sc_, key=sc_.get)
    else: best = ABL
    sc = StandardScaler().fit(tr[WIN_X]); lr = LogisticRegression(C=1.0, max_iter=500).fit(sc.transform(tr[WIN_X]), tr.wins)
    tr['p_win'] = lr.predict_proba(sc.transform(tr[WIN_X]))[:, 1]; _, m, scm = fit_pred(tr, tr.iloc[:5], cols, *best)
    def f(X):
        X = X.copy(); X['p_win'] = lr.predict_proba(sc.transform(X[WIN_X]))[:, 1]
        return X.APP.values + (m.predict(scm.transform(X[cols])) if scm is not None else m.predict(X[cols]))
    return f, best, m, scm
ABL = ('ridge0', 100) if len(sys.argv) < 2 else (sys.argv[1], 100)
rng = np.random.default_rng(0)
def boot_diff(err_a, err_b, gid, season, w=None, B_=1000):
    """moyenne ponderee de err_a - err_b, bootstrap par gardien stratifie par saison."""
    w = np.ones(len(err_a)) if w is None else np.asarray(w, float); d = (np.asarray(err_a) - np.asarray(err_b)) * w
    df = pd.DataFrame(dict(d=d, w=w, g=np.asarray(gid), s=np.asarray(season))).reset_index(drop=True)
    grp = [list(x.groupby('g').indices.values()) for _, x in df.groupby('s')]; offs = [x.index.values for _, x in df.groupby('s')]
    out = []
    for _ in range(B_):
        ii = np.concatenate([np.concatenate([off[gi] for gi in (G[j] for j in rng.integers(0, len(G), len(G)))]) for G, off in zip(grp, offs)])
        out.append(df.d.values[ii].sum() / df.w.values[ii].sum())
    return d.sum() / w.sum(), np.percentile(out, 2.5), np.percentile(out, 97.5)
# ================= 1. decomposition =================
P('=== 1. Decomposition des FP par depart (2018-2025) ===')
H = D[(D.season >= 2018) & (D.season <= 2025)].copy()
H['z_W'] = 3 * H.wins; H['z_SV'] = .2 * H.saves; H['z_GA'] = -H.goalsAgainst; H['z_SO'] = 3 * H.shutouts; H['z_OTL'] = H.otLosses
H['z_SA'] = .2 * H.shotsAgainst; H['z_GAx'] = -1.2 * H.goalsAgainst      # reecriture : FP = 3W + 0,2 SA - 1,2 GA + 3 SO + OTL
COMP = {'victoires (3W)': 'z_W', 'volume de tirs (0,2 SA)': 'z_SA', 'buts accordes (-1,2 GA)': 'z_GAx', 'blanchissages (3 SO)': 'z_SO', 'defaites prol. (OTL)': 'z_OTL'}
vf = H.fp.var(); H = H.sort_values(['gid', 'season', 'date']); H['par'] = H.groupby(['gid', 'season']).cumcount() % 2
P(f'Var(FP par depart) = {vf:.2f} (ET {np.sqrt(vf):.2f}). Part de variance = cov(composante, FP)/var(FP). « Signal saison » = cov(moy. departs pairs, impairs) entre gardiens-saisons de 20+ departs, rapportee a la variance d\'un depart.')
gs = H.groupby(['gid', 'season']).filter(lambda x: len(x) >= 20).groupby(['gid', 'season', 'par'])[list(COMP.values()) + ['fp']].mean().unstack('par')
for nm, c in list(COMP.items()) + [('TOTAL FP', 'fp')]:
    share = np.cov(H[c], H.fp)[0, 1] / vf; sig = np.cov(gs[(c, 0)], gs[(c, 1)])[0, 1]
    P(f'  {nm:26s} moy {H[c].mean():+.3f}  ET/depart {H[c].std():.3f}  part var {share:5.1%}  ET signal gardien-saison {np.sqrt(max(sig, 0)):.3f}  (signal/bruit par depart {max(sig,0)/H[c].var():.2%})')
# erreur reste-de-saison par composante, oracle : si on connaissait la moyenne future d'UNE composante, de combien baisse l'erreur APP ?
R = pd.read_pickle(L + 'revalidation/g6_situations.pkl'); R = R[(R.season <= 2025) | (R.m >= 3)].reset_index(drop=True)
St = D.copy(); St['z_W'] = 3 * St.wins; St['z_SA'] = .2 * St.shotsAgainst; St['z_GAx'] = -1.2 * St.goalsAgainst; St['z_SO'] = 3 * St.shutouts; St['z_OTL'] = St.otLosses
fut = []
for r in R.itertuples():
    x = St[(St.gid == r.gid) & (St.season == r.season) & (St.date > r.date)]
    fut.append({c: x[c].mean() for c in COMP.values()} | {'m_': len(x)} | {'pre_' + c: St[(St.gid == r.gid) & (St.season < r.season) & (St.season >= r.season - 3)][c].mean() for c in COMP.values()})
F_ = pd.DataFrame(fut); R = pd.concat([R, F_], axis=1)
Hr = R[R.season <= 2025]; Eps = lambda p, D_: (np.abs(p - D_.r_fp) * D_.m).sum() / D_.m.sum()
# APP decompose : on attribue a chaque composante sa moyenne de carriere recente (3 saisons), reechelonnee pour sommer a APP
P('\nReste de saison (2018-2025) : erreur APP %.3f. Oracle par composante (on remplace la part de la composante dans APP par sa vraie moyenne future) :' % Eps(Hr.APP, Hr))
pre = Hr[['pre_' + c for c in COMP.values()]].copy(); lgm = St[St.season.between(2015, 2025)][list(COMP.values())].mean()
for c in COMP.values(): pre['pre_' + c] = pre['pre_' + c].fillna(lgm[c])
pre = pre.values; adj = (Hr.APP.values - pre.sum(1)) / len(COMP)
for i, (nm, c) in enumerate(COMP.items()):
    p_ = Hr.APP.values - (pre[:, i] + adj) + Hr[c].values; P(f'  oracle {nm:26s} -> erreur {Eps(p_, Hr):.3f} ({Eps(p_, Hr) - Eps(Hr.APP, Hr):+.3f})')
p_ = Hr.APP.values - (pre[:, 1] + pre[:, 2] + 2 * adj) + Hr['z_SA'].values + Hr['z_GAx'].values; P(f'  oracle tirs + buts ensemble (= % d arrets et volume) -> erreur {Eps(p_, Hr):.3f} ({Eps(p_, Hr) - Eps(Hr.APP, Hr):+.3f})')
p_ = Hr.APP.values - (pre[:, 0] + pre[:, 1] + pre[:, 2] + 3 * adj) + Hr['z_W'].values + Hr['z_SA'].values + Hr['z_GAx'].values; P(f'  oracle victoires + tirs + buts -> erreur {Eps(p_, Hr):.3f}')
# ================= 2-3. modele par depart =================
P('\n=== 2. Modele par depart : choix du candidat sur s-1, appris sur 2013..s-1 ===')
preds = []; MODELS = {}
for s in range(2018, 2027):
    f, best, m, scm = season_model(s); te = D[D.season == s].copy(); te['MOD'] = f(te); MODELS[s] = (f, best, m, scm)
    for nm, cols in SETS.items():
        if nm == '+ p_victoire': continue
        g_, *_ = season_model(s, cols, choose=False); te['abl_' + nm] = g_(te)
    preds.append(te); P(f'  {s} : candidat {best}')
T = pd.concat(preds, ignore_index=True); T['MODr'] = T.MOD
def rep(T_, tag):
    P(f'\n--- {tag} : {len(T_)} departs ---')
    P('  ' + ' | '.join(f'{c} MAE {np.abs(T_[c] - T_.fp).mean():.4f} RMSE {np.sqrt(((T_[c] - T_.fp) ** 2).mean()):.4f}' for c in ('APP', 'MOD')))
    for k_ in ('abs', 'sq'):
        ea = np.abs(T_.MOD - T_.fp) if k_ == 'abs' else (T_.MOD - T_.fp) ** 2; eb = np.abs(T_.APP - T_.fp) if k_ == 'abs' else (T_.APP - T_.fp) ** 2
        d0, lo, hi = boot_diff(ea, eb, T_.gid, T_.season); won = sum((ea[T_.season == s].mean() < eb[T_.season == s].mean()) for s in T_.season.unique())
        P(f'  MOD - APP ({"MAE" if k_ == "abs" else "MSE"}) : {d0:+.4f} [{lo:+.4f} ; {hi:+.4f}], saisons gagnees {won}/{T_.season.nunique()}')
P('Biais moyen (pred - reel) par saison, APP / MOD : ' + ', '.join(f'{s} {(x.APP-x.fp).mean():+.2f}/{(x.MOD-x.fp).mean():+.2f}' for s, x in T.groupby('season')))
rep(T[T.season <= 2025], '2018-2025 par depart'); rep(T[T.season == 2026], '2026-27 par depart')
P(f'\nAblation ({ABL}, sans choix) MSE par depart 2018-2025 / 2026 :')
for nm in SETS:
    if nm == '+ p_victoire': continue
    c = 'abl_' + nm; P(f'  {nm:16s} {((T[c]-T.fp)**2)[T.season<=2025].mean():.4f} / {((T[c]-T.fp)**2)[T.season==2026].mean():.4f}')
P(f'  {"complet (choisi)":16s} {((T.MOD-T.fp)**2)[T.season<=2025].mean():.4f} / {((T.MOD-T.fp)**2)[T.season==2026].mean():.4f}   (APP brut {((T.APP-T.fp)**2)[T.season<=2025].mean():.4f} / {((T.APP-T.fp)**2)[T.season==2026].mean():.4f})')
P('  ET des predictions par depart (2018-2025) : APP %.3f, MOD %.3f' % (T[T.season <= 2025].APP.std(), T[T.season <= 2025].MOD.std()))
sm = season_model(2026, choose=False); P('  (modele 2026 choisi : %s)' % (MODELS[2026][1],)); cf = pd.Series(sm[2].coef_, index=FULL).sort_values(key=abs, ascending=False)
P('  Coefficients ridge 2026 (FP par ET de variable) : ' + ', '.join(f'{k} {v:+.3f}' for k, v in cf.head(10).items()))
# --- reste de saison (meme cible que la reference) ---
P('\n=== Reste de saison (cible de la reference : FP/depart moyens des departs suivants) ===')
rows = []
for r in R[['gid', 'season', 'date', 'm', 'r_fp', 'APP', 'G6']].itertuples():
    x = D[(D.gid == r.gid) & (D.season == r.season) & (D.date > r.date)][['gid', 'season', 'team', 'gameId', 'date']].copy()
    x['asof'] = r.date + pd.Timedelta(days=1); x['sit'] = r.Index; rows.append(x)
X = B.features(pd.concat(rows, ignore_index=True)); X['pr'] = np.nan
for s in range(2018, 2027):
    i = X.season == s; X.loc[i, 'pr'] = MODELS[s][0](X[i])
R['MOD'] = X.groupby('sit').pr.mean(); R['APPx'] = X.groupby('sit').APP.first()
R = R[R.MOD.notna()]
for tag, x in (('2018-2025', R[R.season <= 2025]), ('2026-27', R[R.season == 2026])):
    d0, lo, hi = boot_diff(np.abs(x.MOD - x.r_fp), np.abs(x.APP - x.r_fp), x.gid, x.season, x.m)
    won = sum(Eps(y.MOD, y) < Eps(y.APP, y) for _, y in x.groupby('season'))
    P(f'  {tag} ({len(x)} sit.) : APP {Eps(x.APP, x):.4f} | MOD {Eps(x.MOD, x):.4f} | MOD - APP {d0:+.4f} [{lo:+.4f} ; {hi:+.4f}], saisons gagnees {won}/{x.season.nunique()}  (controle APP recalcule {Eps(x.APPx, x):.4f})')
# --- semaine (g-1.0) ---
P('\n=== Semaine : valeur = somme sur les matchs de la semaine de p_depart(g-1.0, fige au lundi) x FP projetes (variables figees au lundi) ===')
W = pd.concat([pd.read_pickle(O + f'g10_{s}.pkl') for s in range(2016, 2027)], ignore_index=True)
W = W.rename(columns={'monday': 'asof'}).drop(columns='date').merge(D[['gameId', 'date']].drop_duplicates(), on='gameId', how='inner')
W = W.merge(D[['gid', 'season']].drop_duplicates(), on=['gid', 'season'], how='inner')           # gardiens avec au moins un depart dans la saison
XW = B.features(W[['gid', 'season', 'team', 'gameId', 'asof', 'p', 'j', 'date']]); XW['pr'] = np.nan
for s in range(2018, 2027):
    i = XW.season == s; XW.loc[i, 'pr'] = MODELS[s][0](XW[i])
XW = XW.merge(D[['gid', 'gameId', 'fp']], on=['gid', 'gameId'], how='left'); XW['st'] = XW.fp.notna().astype(int); XW['fp'] = XW.fp.fillna(0)   # pas parti = 0 FP (resultat reel)
# calibration de g-1.0 (option) : logistique sur logit(p) et j (rang du match dans la semaine), apprise sur les saisons < s (2016+)
lg_ = lambda p: np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4))); XW['pc'] = np.nan
for s in range(2018, 2027):
    tr = XW[XW.season < s]; Z = lambda x: np.c_[lg_(x.p), lg_(x.p) * x.j, x.j]
    lr = LogisticRegression(C=10, max_iter=500).fit(Z(tr), tr.st); i = XW.season == s; XW.loc[i, 'pc'] = lr.predict_proba(Z(XW[i]))[:, 1]
XW = XW[XW.season >= 2018]
cal = XW.groupby(pd.cut(XW.p, [0, .2, .5, .8, 1]), observed=True).agg(p=('p', 'mean'), pc=('pc', 'mean'), reel=('st', 'mean'))
P('Calibration g-1.0 (2018-2026) par tranche de p : ' + '; '.join(f'{k}: p {r.p:.3f} calibre {r.pc:.3f} reel {r.reel:.3f}' for k, r in cal.iterrows()))
P('FP par depart REEL selon p (2018-2025, departs effectifs) : ' + '; '.join(f'{k}: {v:.2f}' for k, v in XW[(XW.st == 1) & (XW.season <= 2025)].groupby(pd.cut(XW.p, [0, .2, .5, .8, 1]), observed=True).fp.mean().items())
      + ' | APP moyen ' + '; '.join(f'{v:.2f}' for v in XW[(XW.st == 1) & (XW.season <= 2025)].groupby(pd.cut(XW.p, [0, .2, .5, .8, 1]), observed=True).APP.mean()))
G_all = {}
for pcol, ptag in (('p', 'p brut g-1.0'), ('pc', 'p calibre')):
    XW['v_mod'] = XW[pcol] * XW.pr; XW['v_app'] = XW[pcol] * XW.APP
    Wk = XW.groupby(['asof', 'season', 'gid']).agg(p=(pcol, 'sum'), mod=('v_mod', 'sum'), app=('v_app', 'sum'), fp=('fp', 'sum'), napp=('APP', 'first')).reset_index()
    Wk = Wk[Wk.p >= .5]; P(f'\n-- {ptag} --')
    for tag, x in (('2018-2025', Wk[Wk.season <= 2025]), ('2026-27', Wk[Wk.season == 2026])):
        ea, eb = np.abs(x['mod'] - x.fp), np.abs(x.app - x.fp); d0, lo, hi = boot_diff(ea, eb, x.gid, x.season)
        q0, qlo, qhi = boot_diff((x['mod'] - x.fp) ** 2, (x.app - x.fp) ** 2, x.gid, x.season)
        won = sum(ea[x.season == s].mean() < eb[x.season == s].mean() for s in x.season.unique())
        P(f'  {tag} ({len(x)} gardiens-semaines, departs attendus >= 0,5) : MAE APP {eb.mean():.3f} | MOD {ea.mean():.3f} FP/semaine | MOD - APP {d0:+.4f} [{lo:+.4f} ; {hi:+.4f}], saisons {won}/{x.season.nunique()}'
          f' ; MSE {q0:+.3f} [{qlo:+.3f} ; {qhi:+.3f}] ; biais APP {(x.app-x.fp).mean():+.3f} MOD {(x["mod"]-x.fp).mean():+.3f}')
    gains = []
    for (a, s), x in Wk.groupby(['asof', 'season']):
        x = x.nlargest(64, 'napp')
        if len(x) < 10: continue
        v = x[['mod', 'app', 'fp']].values; g_ = []
        for _ in range(300):
            i = rng.choice(len(x), 3, replace=False); y = v[i]
            g_.append(y[np.argsort(-y[:, 0])[:2], 2].sum() - y[np.argsort(-y[:, 1])[:2], 2].sum())
        gains.append((a, s, np.mean(g_)))
    G = pd.DataFrame(gains, columns=['asof', 'season', 'gain']); G_all[pcol] = G
    P('  Decision (proxy equipe d\'Ulysse : 300 trios/semaine parmi les 64 meilleurs APP, 2 actifs = 2 plus hautes valeurs ; gain = FP reels MOD - APP) :')
    for tag, x in (('2018-2025', G[G.season <= 2025]), ('2026-27', G[G.season == 2026])):
        bs = [x.gain.values[rng.integers(0, len(x), len(x))].mean() for _ in range(2000)]
        P(f'    {tag} : {x.gain.mean():+.3f} FP/semaine [{np.percentile(bs, 2.5):+.3f} ; {np.percentile(bs, 97.5):+.3f}], saisons positives {(x.groupby("season").gain.mean() > 0).sum()}/{x.season.nunique()}')
    P('    par saison : ' + ', '.join(f'{s} {v:+.2f}' for s, v in G.groupby('season').gain.mean().items()))
T.to_pickle(O + 'preds_departs.pkl'); Wk.to_pickle(O + 'semaines.pkl'); R.to_pickle(O + 'reste_saison.pkl')
open(HERE + 'model.txt', 'w').write('\n'.join(lines) + '\n')
