"""Idee 09 RECONSTRUITE (durabilite + total de FP restant + fourchettes), pour j3_D_a_dur.py et volet_calc.py (= j3_G_calc.py).
Le script d'origine est perdu : reconstruit d'apres l'usage dans j3_D_a_dur.py / j3_G_calc.py (memes noms de colonnes, memes modeles).
Sorties : lab/kodo_idees/09_fourchettes/U.pkl (situations 2016-2025, n = 5/10/20/30 : variables BASEG + DUR, share_r, dur, fp_rest),
          R_eval.pkl (2017-2025 chronologique : sh_B, sh_D, pd_D, c, of9, fp_rest + variables FQ), T_ranges.pkl (2018-2025 : Q2_0.1/0.5/0.9, y),
          lab/jan3/D_secondaires/sk26x.pkl, tg26x.pkl (saison 2026-27 a jour, depuis sk.pkl / tg.pkl).
Cible : R = matchs d'equipe restants apres le n-ieme match du joueur ; share_r = matchs joues ensuite / R (borne 0-1) ; dur = share_r >= 0,9.
c (FP/match central) : Strange chronologique (chaine_resultats/strange_eval.pkl, V4 sinon MP) si present (of9 = 1), sinon rythme ramene vers l'an passe (K = 10)."""
import os, json, pickle, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from sklearn.ensemble import HistGradientBoostingRegressor as HR, HistGradientBoostingClassifier as HC
L = os.environ.get('LAB', '/home/claude/lab') + '/'; O = L + 'kodo_idees/09_fourchettes/'; DS = L + 'jan3/D_secondaires/'
os.makedirs(O, exist_ok=True); os.makedirs(DS, exist_ok=True)
BASEG = ['n', 'R', 'E', 'sh_cur', 'miss_so', 'gap_max', 'F']
DUR = ['sh1', 'sh2', 'sh3', 'car_sh', 'car_min', 'n_hist', 'age', 'wt', 'hit_g', 'blk_g', 'hit1', 'blk1', 'toi_g', 'o_fp']
FQ = ['n', 'R', 'c', 'sh_D', 'pd_D', 'sh_cur', 'car_sh', 'car_min', 'age', 'F', 'sd_o', 'toi_g', 'hit_g', 'blk_g', 'of9', 'miss_so']
reg = lambda: HR(max_depth=3, learning_rate=.05, max_iter=250, min_samples_leaf=200, l2_regularization=5.0, random_state=0)
clf = lambda: HC(max_depth=3, learning_rate=.05, max_iter=250, min_samples_leaf=200, l2_regularization=5.0, random_state=0)
sk = pd.read_pickle(L + 'sk.pkl'); tgo = pd.read_pickle(L + 'tg.pkl'); C = json.load(open(L + 'careers.json'))
sk[sk.season == 2026].to_pickle(DS + 'sk26x.pkl'); tgo[tgo.season == 2026].to_pickle(DS + 'tg26x.pkl')
sk = sk[sk.toi > 0]
T = sk[sk.season <= 2025].groupby(['season', 'pid']).agg(gp=('fp', 'size'), fp=('fp', 'sum'), hit=('hit', 'sum'), blk=('blk', 'sum')).reset_index()
h = tgo[tgo.season <= 2025]; GSm = h.groupby(['season', 'team']).size().groupby('season').median(); T['share'] = (T.gp / T.season.map(GSm)).clip(0, 1); Ti = T.set_index(['pid', 'season'])
rows = []
for y in range(2016, 2026):
    t6 = tgo[tgo.season == y].copy(); t6['date'] = pd.to_datetime(t6.date); t6 = t6.sort_values(['team', 'date']); t6['ti'] = t6.groupby('team').cumcount() + 1; NT = t6.groupby('team').ti.max()
    s6 = sk[sk.season == y].merge(t6[['gameId', 'team', 'ti']], on=['gameId', 'team'], how='left').sort_values(['pid', 'gameDate'])
    for p, g in s6.groupby('pid'):
        fp = g.fp.values; ti = g.ti.values; teams = g.team.values
        for n in (5, 10, 20, 30):
            if len(g) < n or np.isnan(ti[n - 1]): continue
            tm = teams[n - 1]; E = int(ti[n - 1]); R = int(NT[tm]) - E
            if R < 5: continue
            gaps = np.diff(np.concatenate([[0], ti[:n]])) - 1; m_r = len(g) - n
            r = dict(season=y, pid=p, n=n, E=E, R=R, m_r=m_r, fp_rest=fp[n:].sum(), o_fp=fp[:n].mean(), sd_o=fp[:n].std(ddof=1), sh_cur=min(n / E, 1), miss_so=max(E - n, 0),
                     gap_max=max(np.nanmax(gaps), 0), hit_g=g.hit.values[:n].mean(), blk_g=g.blk.values[:n].mean(), toi_g=g.toi.values[:n].mean() / 60, F=int(g.grp.iloc[0] != 'D'))
            for k in (1, 2, 3): r[f'sh{k}'] = Ti.share.get((p, y - k), np.nan)
            prev = [Ti.share.get((p, y - k)) for k in range(1, 7) if (p, y - k) in Ti.index]
            r['n_hist'] = len(prev); r['car_sh'] = np.mean(prev) if prev else np.nan; r['car_min'] = np.min(prev) if prev else np.nan
            if (p, y - 1) in Ti.index: t1 = Ti.loc[(p, y - 1)]; r['hit1'] = t1.hit / t1.gp; r['blk1'] = t1.blk / t1.gp; r['fpg1'] = t1.fp / t1.gp
            b = C.get(str(p), {}).get('b'); r['age'] = (y - int(b[:4]) - (1 if b[5:7] >= '09' else 0)) if b else np.nan
            r['wt'] = C.get(str(p), {}).get('w') or np.nan; rows.append(r)
    print(y, 'situations', sum(1 for r in rows if r['season'] == y), flush=True)
U = pd.DataFrame(rows); U['share_r'] = (U.m_r / U.R).clip(0, 1); U['dur'] = (U.share_r >= .9).astype(int)
for c in ('hit1', 'blk1', 'fpg1'):
    if c not in U: U[c] = np.nan
U.to_pickle(O + 'U.pkl'); print('U', len(U), '| part jouee moyenne', round(U.share_r.mean(), 3), '| >= 90 %', round(U.dur.mean(), 3))
# c central : Strange chronologique si disponible
SE = L + 'chaine_resultats/strange_eval.pkl'; U['of9'] = 0.0
U['c'] = np.where(U.fpg1.notna(), (U.n * U.o_fp + 10 * U.fpg1.fillna(0)) / (U.n + 10), U.o_fp)
if os.path.exists(SE):
    res = pickle.load(open(SE, 'rb')); src = 'v4' if 'v4' in res else next(iter(res)); RS = res[src][1][['pid', 'season', 'n', 'rF']]
    U = U.merge(RS, on=['pid', 'season', 'n'], how='left'); U['of9'] = U.rF.notna().astype(float); U['c'] = U.rF.fillna(U.c); U = U.drop(columns='rF')
    print('c = Strange', src, 'pour', round(U.of9.mean(), 3), 'des situations')
R = []
for s in range(2017, 2026):
    tr = U[U.season < s]; te = U[U.season == s].copy()
    te['sh_B'] = np.clip(reg().fit(tr[BASEG], tr.share_r).predict(te[BASEG]), 0, 1)
    te['sh_D'] = np.clip(reg().fit(tr[BASEG + DUR], tr.share_r).predict(te[BASEG + DUR]), 0, 1)
    te['pd_D'] = clf().fit(tr[BASEG + DUR], tr.dur).predict_proba(te[BASEG + DUR])[:, 1]; R.append(te)
RE = pd.concat(R, ignore_index=True); RE.to_pickle(O + 'R_eval.pkl')
eB = np.abs(RE.sh_B * RE.R * RE.c - RE.fp_rest); eD = np.abs(RE.sh_D * RE.R * RE.c - RE.fp_rest); e1 = np.abs(RE.R * RE.c - RE.fp_rest)
print(f'R_eval 2017-2025 : MAE total restant  part=1 {e1.mean():.3f} | base {eB.mean():.3f} | durabilite {eD.mean():.3f}')
RE['That'] = RE.sh_D * RE.R * RE.c; RE['ratio'] = RE.fp_rest / RE.That.clip(lower=1); TR = []
for s in range(2018, 2026):
    tr = RE[RE.season < s]; te = RE[RE.season == s].copy()
    for q in (.1, .5, .9):
        m = HR(loss='quantile', quantile=q, max_depth=3, learning_rate=.05, max_iter=200, min_samples_leaf=200, random_state=0).fit(tr[FQ].astype(float), tr.ratio)
        te[f'Q2_{q}'] = np.clip(m.predict(te[FQ].astype(float)), 0, None) * te.That.clip(lower=1)
    a = np.sort(te[['Q2_0.1', 'Q2_0.5', 'Q2_0.9']].values, axis=1); te['Q2_0.1'], te['Q2_0.5'], te['Q2_0.9'] = a[:, 0], a[:, 1], a[:, 2]
    te['y'] = te.fp_rest; TR.append(te[['pid', 'season', 'n', 'y', 'That', 'Q2_0.1', 'Q2_0.5', 'Q2_0.9']])
TR = pd.concat(TR, ignore_index=True); TR.to_pickle(O + 'T_ranges.pkl')
print('T_ranges 2018-2025 : couverture brute P10-P90', round(((TR.y >= TR['Q2_0.1']) & (TR.y <= TR['Q2_0.9'])).mean(), 3), '(cible 80 % apres elargissement)')
