"""Doctor Strange, version production 2026-27 (reprend j3_A_tune.py fin, j3_A_hist_spec.py, j3_A_2026.py ; xG V4 par defaut, XG_PROD=mp possible).
(1) corrections finales : ridge alpha 50 entraine sur 2018-2025 (Strange : BS sur X0sh ; Xavier : BX sur X0h) -> ridge_prod.pkl, Q_<src>_train.pkl
(2) constantes en espace brut (formule + ridge) -> strange_prod_constantes.json (controle : redonne sklearn)
(3) verification 2026-27 a n = 10 et 20 (matchs suivants deja joues, >= 5) : Strange vs Xavier vs formule app, placebo -> verif_2026.pkl
(4) projections courantes (dernier match de chaque patineur) + decomposition de l'ecart Strange - Xavier -> projections_2026-27.csv
Entrees : kodo12/OF9_<src>.pkl, OF9_<src>_2026.pkl, P.pkl, x0_prod.pkl ; facultatif : jan3/A_strange_prod/raw/espn_injuries.json (statuts ESPN)."""
import sys, os, json, pickle, unicodedata, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strange_lib import *; from famtest import ridge, boot
SRC = os.environ.get('XG_PROD', 'v4'); AD = L + 'jan3/A_strange_prod/'; os.makedirs(AD, exist_ok=True)
Q = pd.read_pickle(L + f'kodo12/OF9_{SRC}.pkl'); V26 = pd.read_pickle(L + f'kodo12/OF9_{SRC}_2026.pkl'); chs = pickle.load(open(AD + 'x0_prod.pkl', 'rb'))
Q.to_pickle(AD + f'Q_{SRC}_train.pkl')
# ---- (1) ridge final
FIN = {}
for nm, cols, x0c, lo in (('strange', BS, 'X0sh', 2018), ('xavier', BX, 'X0h', 2018), ('strange_1625', BS, 'X0sh', 2016), ('xavier_1625', BX, 'X0h', 2016)):
    tr = Q[Q.season.between(lo, 2025) & Q.r_fp.notna()]
    FIN[nm] = (ridge().fit(mk(tr, cols), tr.r_fp - tr[x0c], ridge__sample_weight=tr.m), cols, x0c)
    print(nm, 'ridge final : lignes', len(tr), 'saisons', lo, '-', 2025)
pickle.dump(FIN, open(AD + 'ridge_prod.pkl', 'wb'))
# ---- (2) constantes
def raw(pipe, cols):
    imp, sc, rd = pipe.named_steps['simpleimputer'], pipe.named_steps['standardscaler'], pipe.named_steps['ridge']
    names = list(cols) + [c + '_x' for c in cols if c not in ('n', 'F')]
    w = rd.coef_ / sc.scale_; const = rd.intercept_ - (rd.coef_ * sc.mean_ / sc.scale_).sum()
    nf = len(names); ind = {names[i]: float(w[nf + j]) for j, i in enumerate(imp.indicator_.features_)}
    return dict(constante=float(const), colonnes=[dict(nom=nm, poids=float(w[i]), imputation=float(imp.statistics_[i]), poids_si_manquant=ind.get(nm, 0.0)) for i, nm in enumerate(names)])
CST = dict(source_xg=SRC, bareme=SC, KAPP=KAPP, formule_strange=chs[2026], formule_strange_reglage_2025=chs[2025], ridge_strange=raw(*FIN['strange'][:2]), ridge_xavier=raw(*FIN['xavier'][:2]))
json.dump(CST, open(AD + 'strange_prod_constantes.json', 'w'), indent=1, ensure_ascii=False)
def pred_raw(D, r, cols):
    X = mk(D, cols); pr = np.full(len(D), r['constante'])
    for c in r['colonnes']:
        v = X[c['nom']].values; miss = np.isnan(v); pr += c['poids'] * np.where(miss, c['imputation'], v) + c['poids_si_manquant'] * miss
    return pr
# ---- (3) verification 2026-27
def predict(C):
    C = C.copy()
    if 'S10_toi' in C: C['X0h'] = x0row(C, APP).values; C['X0sh'] = x0row(C, chs[2026]).values   # sinon : X0 deja calcules par x0_v7ps.py (OF9_*_2026)
    for nm in ('strange', 'xavier'):
        pipe, cols, x0c = FIN[nm]; C[nm] = C[x0c] + pipe.predict(mk(C, cols))
    return C
for nm in ('strange', 'xavier'):
    d = np.abs(pred_raw(V26, CST['ridge_' + nm], FIN[nm][1]) - FIN[nm][0].predict(mk(V26, FIN[nm][1]))).max(); print(nm, 'controle espace brut : ecart max', float(d))
V = V26[V26.n.isin([10, 20]) & V26.b_g.notna()].copy(); V = predict(V); V = V[V.m >= 5].reset_index(drop=True)
V['corr_s'] = V.strange - V.X0sh; V['strange_pl'] = V.X0sh + V.groupby('n').corr_s.transform(lambda x: x.sample(frac=1, random_state=3).values)
V.to_pickle(AD + 'verif_2026.pkl')
print(f'\nverification 2026-27 : {len(V)} projections ({V.groupby("n").size().to_dict()}), {V.pid.nunique()} joueurs ; erreur |FP/match| ponderee par matchs suivants ; ecart vs Xavier, IC 95 %')
W = V.m.values; e = {k: np.abs(V[k].values - V.r_fp.values) * W for k in ('strange', 'xavier', 'X0h', 'X0sh', 'strange_pl')}
for k_ in e:
    d = e[k_] - e['xavier']; rng = np.random.default_rng(0); grp = list(V.groupby('pid').indices.values())
    bs = [np.concatenate([grp[j] for j in rng.integers(0, len(grp), len(grp))]) for _ in range(1000)]; dd = [d[i].sum() / W[i].sum() for i in bs]
    print(f'  {k_:11s} {e[k_].sum()/W.sum():.4f}  {d.sum()/W.sum():+.4f} [{np.percentile(dd,2.5):+.4f} ; {np.percentile(dd,97.5):+.4f}]')
# ---- (4) projections courantes
P_ = pd.read_pickle(L + 'kodo12/P.pkl'); T26 = P_[P_.season == 2026][SKC].copy()
C, Tf = feats_core(T26, 2026, toily(P_[P_.season == 2025]), last=True); nb = len(C); C = C[C.b_g.notna()].copy()
pg = load_pg(SRC); C = add_xg(C, Tf, pg, career_table(pg, P_), 2026); C = predict(C); print('\nprojections courantes :', nb, 'patineurs ;', nb - len(C), 'sans base v7.1')
def contrib(pipe, D, cols):
    X = mk(D, cols); imp, sc, rd = pipe.named_steps['simpleimputer'], pipe.named_steps['standardscaler'], pipe.named_steps['ridge']
    Z = sc.transform(imp.transform(X)); names = list(X.columns) + [X.columns[i] + '__manq' for i in imp.indicator_.features_]
    Cn = pd.DataFrame(Z * rd.coef_, columns=names, index=D.index)
    root = lambda s: s.replace('__manq', '').replace('_x', '') if s not in ('n', 'F') else s
    return Cn.T.groupby([root(s) for s in names]).sum().T, rd.intercept_
FAM = {'contexte': ['X0sh', 'X0h', 'base_fp_h', 'o_fp', 'n', 'F'], 'xG': ['fin', 'onl'], 'chance_kodo': ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car'], 'merite': ['merit_pts', 'rk_t'], 'confiance': ['rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']}
CS, iS = contrib(FIN['strange'][0], C, FIN['strange'][1]); CX, iX = contrib(FIN['xavier'][0], C, FIN['xavier'][1])
assert np.allclose(C.X0sh + CS.sum(axis=1) + iS, C.strange) and np.allclose(C.X0h + CX.sum(axis=1) + iX, C.xavier)
_, PS = x0row(C, chs[2026], parts=True); _, PA = x0row(C, APP, parts=True)
for c in ST: C['f_' + c] = PS[c] - PA[c]
C['c_formule'] = C.X0sh - C.X0h
for f, cols in FAM.items(): C['c_' + f] = CS[[c for c in cols if c in CS]].sum(axis=1) - CX[[c for c in cols if c in CX]].sum(axis=1)
C['c_contexte'] += iS - iX
C['c_formule_nette'] = C.c_formule + C.c_contexte        # RECONSTRUIT : formule + recalage de contexte (definition d'origine perdue)
C['ecart'] = C.strange - C.xavier
assert np.allclose(C.ecart, C[['c_formule'] + ['c_' + f for f in FAM]].sum(axis=1))
sk = pd.read_pickle(L + 'sk.pkl'); names = sk[sk.season >= 2024].sort_values('gameDate')[['pid', 'name']].drop_duplicates('pid', keep='last')
last = T26.sort_values('gameDate').groupby('pid').tail(1)[['pid', 'team', 'gameDate']].rename(columns={'gameDate': 'dernier_match'})
C = C.drop(columns=['team'], errors='ignore').merge(names, on='pid', how='left').merge(last, on='pid')
tg = T26[['gameId', 'team', 'gameDate']].drop_duplicates()
C['matchs_equipe_manques'] = [int(((tg.team == r.team) & (tg.gameDate > r.dernier_match)).sum()) for r in C.itertuples()]
norm = lambda s: unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower().replace('.', '').replace('-', ' ').strip()
IJ = {}; fi = AD + 'raw/espn_injuries.json'
if os.path.exists(fi):
    for t in json.load(open(fi))['injuries']:
        for x in t['injuries']:
            a = x['athlete']; IJ[norm(a['displayName'])] = (x['status'], (x.get('details') or {}).get('returnDate'), (x.get('details') or {}).get('type'))
else: print('ATTENTION : pas de statuts ESPN (raw/espn_injuries.json) ; blessure deduite des matchs d equipe manques seulement')
S3 = [IJ.get(norm(n), (None, None, None)) for n in C.name]; C['espn_statut'] = [s[0] for s in S3]; C['espn_retour'] = [s[1] for s in S3]; C['espn_blessure'] = [s[2] for s in S3]
C['blesse_longue_duree'] = ((C.espn_statut.isin(['Injured Reserve', 'Out']) & (C.espn_retour.isna() | (C.espn_retour.fillna('9999') > '2027-01-10'))) | (C.matchs_equipe_manques >= 10)).map({True: 'oui', False: 'non'})
C['actif'] = ((C.matchs_equipe_manques <= 3) & (C.blesse_longue_duree == 'non')).map({True: 'oui', False: 'non'})
LAB = {'c_formule': 'formule (K, demi-vies, role)', 'c_contexte': 'contexte (niveau, n, poste)', 'c_xG': 'xG (fin, onl)', 'c_chance_kodo': 'chance Kodo', 'c_merite': 'merite', 'c_confiance': 'confiance de l entraineur'}
def explain(r):
    comps = sorted(LAB, key=lambda c: -abs(getattr(r, c))); return f"{LAB[comps[0]]} {getattr(r, comps[0]):+.2f} ; puis {LAB[comps[1]]} {getattr(r, comps[1]):+.2f}"
C['explication'] = [explain(r) for r in C.itertuples()]
cols = ['pid', 'name', 'team', 'grp', 'n', 'dernier_match', 'matchs_equipe_manques', 'espn_statut', 'espn_retour', 'blesse_longue_duree', 'actif',
        'strange', 'xavier', 'ecart', 'X0sh', 'X0h', 'o_fp', 'base_fp_h', 'c_formule', 'c_formule_nette', 'c_contexte', 'c_xG', 'c_chance_kodo', 'c_merite', 'c_confiance'] + ['f_' + c for c in ST] + \
       ['fin', 'onl', 'ipp', 'ipp_car', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'rk_vs_all', 'explication']
OUT = C[C.n >= 5][cols].rename(columns={'name': 'nom', 'team': 'equipe', 'grp': 'poste', 'n': 'matchs_joues', 'strange': 'strange_fp_match', 'xavier': 'xavier_fp_match',
        'ecart': 'ecart_strange_moins_xavier', 'X0sh': 'formule_strange', 'X0h': 'formule_app', 'o_fp': 'fp_match_saison', 'base_fp_h': 'base_v71_fp_match'}).sort_values('strange_fp_match', ascending=False)
num = OUT.select_dtypes('number').columns.difference(['pid', 'matchs_joues', 'matchs_equipe_manques']); OUT[num] = OUT[num].round(3)
OUT.to_csv(AD + 'projections_2026-27.csv', index=False)
print(len(OUT), 'patineurs (>= 5 matchs) ;', int((OUT.actif == 'oui').sum()), 'actifs | ecart Strange - Xavier moyen', round(OUT.ecart_strange_moins_xavier.mean(), 3), '| corr', round(OUT.strange_fp_match.corr(OUT.xavier_fp_match), 4))
print(OUT.head(15)[['nom', 'equipe', 'poste', 'matchs_joues', 'strange_fp_match', 'xavier_fp_match', 'explication']].to_string(index=False))
