# Idee 05 : version allegee de ki_05_test.py (meme modele que famtest : ridge + arbres sur le residu de X0sh, chronologique 2018-2025),
# une seule passe par variante, resultats en cache, comparaisons appariees vs Strange actuel (IC bootstrap par joueur, saisons gagnees).
import numpy as np, pandas as pd, sys, os, pickle, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, '/home/claude/scripts'); from famtest import mk
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingRegressor as H
L = '/home/claude/lab/'; OUT = L + 'kodo_idees/05_chance_normes/'
Q = pd.read_pickle(L + 'kodo12/OF9_honnete.pkl').merge(pd.read_pickle(OUT + 'feat.pkl'), on=['pid', 'season', 'n'], how='left')
Q['tot_luck'] = Q.lk_ipp + Q.ipp_reg * Q.onl; Q['tot_fp'] = 3 * Q.lk_sh + 2 * Q.lk_a
SB = ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl']
NEW = ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']
KEEP = [c for c in NEW if c not in ('ipp_car', 'd_ipp', 'kluck')]
R1 = ['ipp_reg', 'd_ipp_reg', 'lk_ipp']; R2 = ['ipp_es_reg', 'lk_ipp_es']; OTH = ['sh_reg', 'lk_sh', 'ar_reg', 'lk_a', 'tot_luck', 'tot_fp']
ALL = R1 + R2 + OTH + ['ipp_vs_nrm']
for c in ALL: Q[c + '__pl'] = Q.groupby(['season', 'n'])[c].transform(lambda x: x.sample(frac=1, random_state=3).values)
V = {'REF Strange actuel': SB + NEW,
     'R1 remplace par IPP regressee (toutes sit.)': SB + KEEP + R1,
     'R2 remplace par IPP forces egales regressee': SB + KEEP + R2,
     'R4 remplace par R1 + %tir + passes + total': SB + KEEP + R1 + OTH,
     'A35 ajout %tir + passes + total': SB + NEW + OTH,
     'A6 ajout tout': SB + NEW + ALL,
     'A6P placebo (tout brasse)': SB + NEW + [c + '__pl' for c in ALL]}
O = Q[Q.season >= 2016].reset_index(drop=True); TE = O[O.season >= 2018]
grp = [i.values for _, i in TE.reset_index(drop=True).groupby('pid').groups.items()]; rng = np.random.default_rng(0)
BS = [np.concatenate([grp[j] for j in rng.integers(0, len(grp), len(grp))]) for _ in range(600)]
def run(cols):
    pr = np.full((len(TE), 2), np.nan); idx = 0; out = []
    for s in range(2018, 2026):
        tr = O[(O.season < s) & O.r_fp.notna()]; te = O[O.season == s]
        m = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50)); m.fit(mk(tr, cols), tr.r_fp - tr.X0sh, ridge__sample_weight=tr.m)
        h = H(max_depth=3, learning_rate=.04, max_iter=250, min_samples_leaf=300, l2_regularization=5.0, random_state=0); h.fit(tr[cols], tr.r_fp - tr.X0sh, sample_weight=tr.m)
        out.append(np.column_stack([te.X0sh + m.predict(mk(te, cols)), te.X0sh + h.predict(te[cols])]))
    return np.vstack(out)
E = {}
y = TE.r_fp.values; w = TE.m.values; sea = TE.season.values
for k, cols in V.items():
    f = OUT + 'cache_' + k.split()[0] + '.npy'
    P = np.load(f) if os.path.exists(f) else run(cols); np.save(f, P)
    E[k] = np.abs(P - y[:, None]) * w[:, None]
    line = f'{k:46s} err ridge {E[k][:,0].mean():.3f} arbres {E[k][:,1].mean():.3f}'
    if k != 'REF Strange actuel':
        for j, nm in ((0, 'ridge'), (1, 'arbres')):
            d = E[k][:, j] - E['REF Strange actuel'][:, j]; dd = [d[i].mean() for i in BS]
            line += f' | {nm} {d.mean():+.4f} [{np.percentile(dd,2.5):+.4f};{np.percentile(dd,97.5):+.4f}] {sum(d[sea==s].mean()<0 for s in range(2018,2026))}/8'
    print(line, flush=True)
pickle.dump({k: v.mean(0) for k, v in E.items()}, open(OUT + 'resume.pkl', 'wb'))
