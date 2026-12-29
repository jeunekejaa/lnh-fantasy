"""Bilan 2 semaines (15-28 dec. 2026) : prevision par match des patineurs, chronologie stricte (donnees < jour).
Modeles : Strange (formule chs[2026] + ridge prod), Xavier (formule app + ridge Xavier), naif (FP/match de la saison a date),
app journalisee (journal/2026-12-28_hebdo_app.csv, jour du 28 seulement).
Donnees : lab/sk.pkl (<= 22 dec.) + lab/bilan_2sem/sk_ext.pkl (26-28 dec., maj_bilan.py = maj_donnees.py, sorties deplacees).
xG V4 (fin, onl, ipp, kluck) : player_games.pkl couvre jusqu'au 22 dec. Jours <= 22 : add_xg de production (exact).
Jours 26-28 : variables xG en taux sur les matchs couverts seulement (les matchs sans xG ne comptent pas comme 0)."""
import os, sys, pickle, json
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/labo-cloud-wt/labo-cloud/chaine')
from strange_lib import *
OUT = os.path.dirname(os.path.abspath(__file__)) + '/'; AD = L + 'jan3/A_strange_prod/'
FIN = pickle.load(open(AD + 'ridge_prod.pkl', 'rb')); chs = pickle.load(open(AD + 'x0_prod.pkl', 'rb'))
P = load_P(); P25 = P[P.season == 2025]; TL = toily(P25)
P26 = P[P.season == 2026].copy(); P26['gameDate'] = pd.to_datetime(P26.gameDate)
E = pd.read_pickle(L + 'bilan_2sem/sk_ext.pkl'); E = E[E.toi > 0].copy(); E['toi'] = E.toi / 60.0; E['gameDate'] = pd.to_datetime(E.gameDate)
E['fp'] = sum(SC[c] * E[c] for c in ST)
assert not set(E.gameId) & set(P26.gameId)
T_all = pd.concat([P26[SKC], E[SKC]], ignore_index=True)
NAMES = pd.concat([pd.read_pickle(L + 'sk.pkl')[['pid', 'name']], E[['pid', 'name']]]).drop_duplicates('pid', keep='last').set_index('pid').name
pg = load_pg('v4'); Wc = career_table(pg, P); XGG = set(pg.gameId)

def add_xg_cov(C, T, y):
    """variante : sommes et denominateur sur les matchs avec xG seulement."""
    C = C.drop(columns=[c for c in XG_COLS + ['ppg_car'] if c in C], errors='ignore')
    X = T[['pid', 'gameId', 'k', 'g', 'a']].merge(pg[['pid', 'gameId', 'ixg', 'ongf', 'onxgf']], on=['pid', 'gameId'], how='left').sort_values(['pid', 'k'])
    cov = X.ixg.notna(); gb = X.groupby('pid')
    for c in ['g', 'a']: X['c_' + c] = gb[c].transform('cumsum'); X['v_' + c] = (X[c] * cov).groupby(X.pid).cumsum()
    for c in ['ixg', 'ongf', 'onxgf']: X['v_' + c] = X[c].where(cov, 0).fillna(0).groupby(X.pid).cumsum()
    X['c_cov'] = cov.groupby(X.pid).cumsum()
    C = C.merge(X[['pid', 'k', 'c_g', 'c_a', 'v_g', 'v_a', 'v_ixg', 'v_ongf', 'v_onxgf', 'c_cov']], on=['pid', 'k'], how='left')
    nc = C.c_cov.where(C.c_cov > 0)
    C['fin'] = (C.v_g - C.v_ixg) / nc; C['onl'] = (C.v_ongf - C.v_onxgf) / nc
    C['ipp'] = ((C.v_g + C.v_a) / C.v_ongf.replace(0, np.nan)).where(C.c_cov > 0)
    C = C.merge(career(Wc, y), on='pid', how='left'); C['d_ipp'] = C.ipp - C.ipp_car
    C['kluck'] = (C.ipp_car * C.v_ongf - (C.v_g + C.v_a)) / nc; C['d_car'] = (C.c_g + C.c_a) / C.n - C.ppg_car
    return C.drop(columns=['c_g', 'c_a', 'v_g', 'v_a', 'v_ixg', 'v_ongf', 'v_onxgf', 'c_cov'])

def project(day):
    T = T_all[T_all.gameDate < day].copy()
    C, Tf = feats_core(T, 2026, TL, last=True)
    full = set(T.gameId) <= XGG
    C = add_xg(C, Tf, pg, Wc, 2026) if full else add_xg_cov(C, Tf, 2026)
    C['X0h'] = x0row(C, APP).values; X0s, parts = x0row(C, chs[2026], parts=True); C['X0sh'] = X0s.values
    for c in ST: C['px_' + c] = (parts[c] / SC[c]).values; C['pn_' + c] = C['o_' + c] / C.n
    ok = C.b_g.notna()
    for nm in ('strange', 'xavier'):
        pipe, cols, x0c = FIN[nm]; C[nm] = np.nan; C.loc[ok, nm] = C.loc[ok, x0c] + pipe.predict(mk(C[ok], cols))
    C['naif'] = C.o_fp
    return C[['pid', 'n', 'grp', 'strange', 'xavier', 'naif', 'X0sh', 'X0h'] + ['px_' + c for c in ST] + ['pn_' + c for c in ST]].assign(xg_complet=full)

DAYS = sorted(d for d in T_all.gameDate.unique() if pd.Timestamp('2026-12-15') <= d <= pd.Timestamp('2026-12-29'))
R = []
for d in DAYS:
    C = project(d); A = T_all[T_all.gameDate == d].copy()
    A['fp_reel'] = A.fp + (A.g >= 3)                        # +1 tour du chapeau (bareme ligue)
    X = A.merge(C.rename(columns={'grp': 'grp_p'}), on='pid', how='left'); X['jour'] = d; R.append(X)
    print(d.date(), len(A), 'patineurs ; sans prevision Strange', int(X.strange.isna().sum()), flush=True)
R = pd.concat(R, ignore_index=True)
# controle : projection au 26 dec. (donnees <= 22) vs projections_2026-27.csv
PR = pd.read_csv(AD + 'projections_2026-27.csv').set_index('pid')
c26 = R[R.jour == pd.Timestamp('2026-12-26')].set_index('pid').join(PR[['strange_fp_match', 'xavier_fp_match']], how='inner')
print('controle vs projections_2026-27.csv (26 dec.) : n', len(c26), 'ecart max Strange', round((c26.strange - c26.strange_fp_match).abs().max(), 4),
      'Xavier', round((c26.xavier - c26.xavier_fp_match).abs().max(), 4))
# app journalisee (lundi 28)
J = pd.read_csv(OUT + '../journal/2026-12-28_hebdo_app.csv').rename(columns={'id LNH': 'pid', 'FP/match': 'app_journal'})
R = R.merge(J[['pid', 'semaine', 'app_journal']].assign(jour=pd.Timestamp('2026-12-28')).drop(columns='semaine'), on=['pid', 'jour'], how='left')
R['nom'] = R.pid.map(NAMES)
R.to_pickle(L + 'bilan_2sem/R.pkl')
