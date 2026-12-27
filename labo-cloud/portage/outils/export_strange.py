"""Doctor Strange (production 2026-27) : tables + etat de reprise (backfill) pour l'app, et vecteurs de test Node.
Usage : export_strange.py [CUT]   CUT = dernier gameId inclus dans l'etat (defaut : tout ce que le labo a).
Sorties : lab/portage/strange_etat_<CUT>.json (tables + etat par joueur), lab/portage/strange_ref.json (projections Python, toutes donnees),
          lab/portage/strange_suite_<CUT>.json (lignes de match > CUT, pour rejouer en JS)."""
import sys, os, json, math, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/scripts/chaine')
from strange_lib import *
OUTD = '/home/claude/lab/portage/'; os.makedirs(OUTD, exist_ok=True)
CST = json.load(open(L + 'jan3/A_strange_prod/strange_prod_constantes.json'))
CH = CST['formule_strange']
P_ = pd.read_pickle(L + 'kodo12/P.pkl'); T26 = P_[P_.season == 2026][SKC].copy(); TLY = toily(P_[P_.season == 2025])
CUT = int(sys.argv[1]) if len(sys.argv) > 1 else int(T26.gameId.max())
pg = load_pg('v4'); WC = career_table(pg, P_)
def pred_raw(D, r, cols):
    X = mk(D, cols); pr = np.full(len(D), r['constante'])
    for c in r['colonnes']:
        v = X[c['nom']].values.astype(float); miss = np.isnan(v); pr += c['poids'] * np.where(miss, c['imputation'], v) + c['poids_si_manquant'] * miss
    return pr
def project(T):
    C, Tf = feats_core(T, 2026, TLY, last=True); C = C[C.b_g.notna()].copy(); C = add_xg(C, Tf, pg, WC, 2026)
    C['X0sh'] = x0row(C, CH).values; C['strange'] = C.X0sh + pred_raw(C, CST['ridge_strange'], BS); return C, Tf
# ---- reference (toutes les donnees) + controle contre projections_2026-27.csv
C, _ = project(T26)
pr = pd.read_csv(L + 'jan3/A_strange_prod/projections_2026-27.csv')
m = C.merge(pr[['pid', 'strange_fp_match', 'formule_strange']], on='pid')
print('reference : ', len(C), 'patineurs ; controle vs projections_2026-27.csv (arrondi 3) : ecart max strange', float((m.strange.round(3) - m.strange_fp_match).abs().max()), '| formule', float((m.X0sh.round(3) - m.formule_strange).abs().max()))
FE = ['n', 'F', 'o_fp', 'base_fp_h', 'X0sh', 'strange'] + [c for c in BS if c not in ('X0sh',)]
json.dump({str(int(r.pid)): {k: (None if pd.isna(getattr(r, k)) else float(getattr(r, k))) for k in FE} for r in C.itertuples()}, open(OUTD + 'strange_ref.json', 'w'))
# ---- etat a CUT : journaux de match de la saison (une ligne par patineur x match, toi en secondes) + cumuls xG V4 par joueur + tables
Tc = T26[T26.gameId <= CUT].copy()
f = lambda v: None if v is None or (isinstance(v, float) and math.isnan(v)) else (float(v) if not float(v).is_integer() else int(v))
X = Tc[['pid', 'gameId']].merge(pg[['pid', 'gameId', 'ixg', 'ongf', 'onxgf']], on=['pid', 'gameId'], how='left')
xg = X.assign(cov=X.ixg.notna().astype(int)).fillna({'ixg': 0, 'ongf': 0, 'onxgf': 0}).groupby('pid')[['ixg', 'ongf', 'onxgf', 'cov']].sum()
logs = {}
for r in Tc.sort_values(['pid', 'gameDate', 'gameId']).itertuples():
    logs.setdefault(str(int(r.pid)), []).append([int(r.gameId) - 2026020000, r.team, r.grp, int(round(r.toi * 60))] + [int(getattr(r, c)) for c in ST])
dates = {str(int(g) - 2026020000): str(d)[:10] for g, d in Tc[['gameId', 'gameDate']].drop_duplicates('gameId').itertuples(index=False)}
B = base(2026).set_index('pid'); CA = career(WC, 2026).set_index('pid'); TL = TLY.set_index('pid')
pids = sorted(set(B.index) | set(int(p) for p in logs))
tables = {str(int(p)): [f(B.loc[p, 'b_' + c]) if p in B.index else None for c in ST] + [f(TL.toi_ly.get(p, np.nan)), f(CA.ipp_car.get(p, np.nan)) if p in CA.index else None, f(CA.ppg_car.get(p, np.nan)) if p in CA.index else None] for p in pids}
HL = sorted(set([h for h in CH['H'].values() if h] + [CH['rh']] if CH['rh'] else [h for h in CH['H'].values() if h]))
json.dump(dict(cut=CUT, saison=2026, base_gid=2026020000, ordre_log=['gid-base', 'team', 'grp', 'toi_s'] + ST, ordre_table=['b_' + c for c in ST] + ['toi_ly', 'ipp_car', 'ppg_car'],
               lam={str(h): 0.5 ** (1 / h) for h in HL}, formule=CH, KAPP=KAPP, bareme=SC, ROLE=list(ROLE), ridge=CST['ridge_strange'],
               logs=logs, dates=dates, xg={str(int(p)): [f(v.ixg), f(v.ongf), f(v.onxgf), int(v['cov'])] for p, v in xg.iterrows()}, tables=tables),
          open(OUTD + f'strange_etat_{CUT}.json', 'w'), separators=(',', ':'))
etat = logs
# ---- suite (matchs > CUT) pour le test
S2 = T26[T26.gameId > CUT].merge(pg[['pid', 'gameId', 'ixg', 'ongf', 'onxgf']], on=['pid', 'gameId'], how='left').sort_values(['gameDate', 'gameId'])
json.dump([[int(r.gameId), str(r.gameDate)[:10], int(r.pid), r.team, r.grp, float(r.toi)] + [int(getattr(r, c)) for c in ST] + [f(r.ixg), f(r.ongf), f(r.onxgf)] for r in S2.itertuples()], open(OUTD + f'strange_suite_{CUT}.json', 'w'))
print('etat a', CUT, ':', len(etat), 'joueurs ;', len(tables), 'lignes de tables ; suite', len(S2), 'lignes', S2.gameId.nunique(), 'matchs ;', os.path.getsize(OUTD + f'strange_etat_{CUT}.json') // 1024, 'Ko')
