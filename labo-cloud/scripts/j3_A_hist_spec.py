# j3 (A_strange_prod) : (1) reference historique dans les memes unites que la verif 2026 (n = 10 et 20, FP/match ponderee) ;
# (2) export des constantes finales (formule + ridge en espace brut) pour SPEC.md / Apps Script -> strange_prod_constantes.json
import numpy as np, pandas as pd, pickle, json, sys
sys.path.insert(0, '/home/claude/scripts'); from famtest import mk
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
L = '/home/claude/lab/'; OUTD = L + 'jan3/A_strange_prod/'
Q = pd.read_pickle(OUTD + 'Q_v3_train.pkl'); FIN = pickle.load(open(OUTD + 'ridge_prod.pkl', 'rb')); chs = pickle.load(open(OUTD + 'x0_prod.pkl', 'rb'))
out = []
for s in range(2018, 2026):
    tr = Q[(Q.season < s) & Q.r_fp.notna()]; te = Q[Q.season == s].copy()
    for nm in ('strange', 'xavier'):
        _, cols, x0c = FIN[nm]
        p = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50)).fit(mk(tr, cols), tr.r_fp - tr[x0c], ridge__sample_weight=tr.m)
        te[nm] = te[x0c] + p.predict(mk(te, cols))
    out.append(te)
R = pd.concat(out).reset_index(drop=True); rng = np.random.default_rng(0)
print('Historique 2018-2025 (chronologique, ridge seul), cible = FP/match du reste de la saison, ponderee par matchs restants')
for n in (10, 20, None):
    D = R if n is None else R[R.n == n]; D = D.reset_index(drop=True); W = D.m.values
    e = {k: np.abs(D[c].values - D.r_fp.values) * W for k, c in (('strange', 'strange'), ('xavier', 'xavier'), ('app', 'X0h'), ('formule', 'X0sh'))}
    grp = [i.values for _, i in D.groupby('pid').groups.items()]; BS = [np.concatenate([grp[j] for j in rng.integers(0, len(grp), len(grp))]) for _ in range(1000)]
    line = f'  n = {n if n else "toutes"} ({len(D)} lignes) : '
    for k in ('strange', 'app', 'formule'):
        d = e[k] - e['xavier']; dd = [d[i].sum() / W[i].sum() for i in BS]
        line += f"{k} - Xavier {d.sum()/W.sum():+.4f} [{np.percentile(dd,2.5):+.4f};{np.percentile(dd,97.5):+.4f}] | "
    ws = sum((e['strange'][D.season.values == s].sum() < e['xavier'][D.season.values == s].sum()) for s in range(2018, 2026))
    print(line + f"Xavier {e['xavier'].sum()/W.sum():.4f} | Strange gagne {ws}/8 saisons")
# ---- constantes
def raw(pipe, cols, n_example=None):
    imp, sc, rd = pipe.named_steps['simpleimputer'], pipe.named_steps['standardscaler'], pipe.named_steps['ridge']
    names = [c for c in cols] + [c + '_x' for c in cols if c not in ('n', 'F')]
    w = rd.coef_ / sc.scale_; const = rd.intercept_ - (rd.coef_ * sc.mean_ / sc.scale_).sum()
    nf = len(names); ind = {names[i]: float(w[nf + j]) for j, i in enumerate(imp.indicator_.features_)}
    return dict(constante=float(const), colonnes=[dict(nom=nm, poids=float(w[i]), imputation=float(imp.statistics_[i]), poids_si_manquant=ind.get(nm, 0.0)) for i, nm in enumerate(names)])
C = dict(bareme=dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4), KAPP=dict(g=20, a=50, ppp=50, shp=50, sog=5, hit=12, blk=50),
         formule_strange=chs[2026], formule_strange_reglage_2025=chs[2025], ridge_strange=raw(*FIN['strange'][:2]), ridge_xavier=raw(*FIN['xavier'][:2]))
json.dump(C, open(OUTD + 'strange_prod_constantes.json', 'w'), indent=1, ensure_ascii=False)
# controle : la formule en espace brut redonne les predictions sklearn
V = pd.read_pickle(OUTD + 'verif_2026.pkl')
for nm in ('strange', 'xavier'):
    pipe, cols, x0c = FIN[nm]; X = mk(V, cols); r = C['ridge_' + nm]; pr = np.full(len(V), r['constante'])
    for c in r['colonnes']:
        v = X[c['nom']].values; miss = np.isnan(v); pr += c['poids'] * np.where(miss, c['imputation'], v) + c['poids_si_manquant'] * miss
    print(nm, 'controle espace brut : ecart max', float(np.abs(pr - pipe.predict(X)).max()))
for nm in ('strange', 'xavier'):
    r = C['ridge_' + nm]; print(f'\nRIDGE {nm} : constante {r["constante"]:.6f}')
    for c in r['colonnes']: print(f"  {c['nom']:12s} poids {c['poids']:+.6f}  imputation {c['imputation']:.6f}  si_manquant {c['poids_si_manquant']:+.6f}")
