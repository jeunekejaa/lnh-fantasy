"""famtest (reconstruit le 26 dec. 2026) : banc d'essai d'une FAMILLE de variables dans les corrections de Doctor Strange.
Chronologique strict : pour chaque saison s de 2018 a 2025, entrainement sur les saisons < s, test sur s.
Modeles sur le RESIDU (cible - x0) : ridge alpha 50 (imputation + indicateurs de manquants, standardisation, interactions c/sqrt(n) via mk),
ponderation m (matchs restants) ; et arbres HistGB (profondeur 3) sur les memes colonnes brutes.
  rB / hB : base seule ; rF / hF : base + famille ; rP : base + famille brassee (placebo, melangee dans chaque saison x n).
Erreur = moyenne de |prediction - cible| x m. IC 95 % : tirage de joueurs (bootstrap par pid).
Usage : from famtest import famtest, mk ; r, R = famtest(Q, fam, 'nom', base=[...], x0='X0sh')  (R : lignes de test, colonnes rB rF rP hB hF)."""
import sys, os, warnings, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strange_lib import mk
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
warnings.filterwarnings('ignore')
SEASONS = tuple(range(2018, 2026))
ridge = lambda alpha=50: make_pipeline(SimpleImputer(add_indicator=True, keep_empty_features=True), StandardScaler(), Ridge(alpha=alpha))
trees = lambda: HGB(max_depth=3, learning_rate=.04, max_iter=250, min_samples_leaf=300, l2_regularization=5.0, random_state=0)

def boot(d, pid, B=500, seed=0):
    rng = np.random.default_rng(seed); grp = list(pd.Series(np.arange(len(d))).groupby(np.asarray(pid)).indices.values())
    v = [d[np.concatenate([grp[j] for j in rng.integers(0, len(grp), len(grp))])].mean() for _ in range(B)]
    return np.percentile(v, 2.5), np.percentile(v, 97.5)

def famtest(D, fam, label='', base=None, x0='X0sh', target='r_fp', weight='m', seasons=SEASONS, alpha=50, use_trees=not os.environ.get('NOTREES'), placebo=True, show=True, B=500):
    base = list(base); fam = [c for c in fam if c not in base]
    D = D[D[target].notna() & D[x0].notna()].reset_index(drop=True).copy()
    if placebo and fam:
        for c in fam: D[c + '__pl'] = D.groupby(['season', 'n'])[c].transform(lambda x: x.sample(frac=1, random_state=3).values)
    V = {'rB': base, 'rF': base + fam}
    if placebo and fam: V['rP'] = base + [c + '__pl' for c in fam]
    out = []
    for s in seasons:
        tr = D[(D.season < s) & (D[weight] > 0)]; te = D[D.season == s].copy()
        if not len(te) or not len(tr): continue
        res = tr[target] - tr[x0]
        for k, cols in V.items():
            p = ridge(alpha).fit(mk(tr, cols), res, ridge__sample_weight=tr[weight]); te[k] = te[x0] + p.predict(mk(te, cols))
            if use_trees and k in ('rB', 'rF'):
                h = trees().fit(tr[cols].astype(float), res, sample_weight=tr[weight]); te['h' + k[1]] = te[x0] + h.predict(te[cols].astype(float))
        out.append(te)
    R = pd.concat(out, ignore_index=True)
    keep = [c for c in ['pid', 'season', 'n', 'grp', 'F'] if c in R] + [x0] + [c for c in base + fam if c not in (x0, 'n', 'F')] + [target, weight] + [k for k in ('rB', 'rF', 'rP', 'hB', 'hF') if k in R]
    R = R[list(dict.fromkeys(keep))]
    if target != 'r_fp': R['r_fp'] = R[target]
    if weight != 'm': R['m'] = R[weight]
    y, w = R[target].values, R[weight].values; E = {k: np.abs(R[k].values - y) * w for k in [x0, 'rB', 'rF', 'rP', 'hB', 'hF'] if k in R}
    r = dict(label=label, n=len(R), **{'err_' + k: v.mean() for k, v in E.items()})
    for a, b_ in (('rF', 'rB'), ('rP', 'rB'), ('hF', 'hB')):
        if a in E:
            d = E[a] - E[b_]; lo, hi = boot(d, R.pid.values, B); ws = sum(d[R.season.values == s].mean() < 0 for s in sorted(R.season.unique()))
            r[f'd_{a}_{b_}'] = (d.mean(), lo, hi, ws, R.season.nunique())
    if show:
        line = f"{label:40s} n={len(R):6d} | x0 {r['err_' + x0]:.3f} | ridge base {r['err_rB']:.3f} -> +famille {r['err_rF']:.3f}"
        if 'd_rF_rB' in r: d = r['d_rF_rB']; line += f" ({d[0]:+.4f} [{d[1]:+.4f};{d[2]:+.4f}] {d[3]}/{d[4]})"
        if 'd_rP_rB' in r: d = r['d_rP_rB']; line += f" | placebo {d[0]:+.4f} [{d[1]:+.4f};{d[2]:+.4f}]"
        if 'd_hF_hB' in r: d = r['d_hF_hB']; line += f" | arbres {r['err_hB']:.3f} -> {r['err_hF']:.3f} ({d[0]:+.4f} [{d[1]:+.4f};{d[2]:+.4f}] {d[3]}/{d[4]})"
        print(line, flush=True)
    return r, R
