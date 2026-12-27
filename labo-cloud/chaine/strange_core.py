"""Etape « banc d'essai » 1/2 : situations joueur x saison x n (n = 5, 10, 20, 30, 50), saisons 2016-2026, sans xG ni formule.
Entrees : lab/sk.pkl, lab/honest_v71ps_parts/<s>.pkl (base v7.1 par stat), tables xG lab/xg_v4/player_games.pkl et/ou lab/xg_mp/player_games.pkl.
Sorties : lab/kodo12/P.pkl (patineur x match, k, toi en min, + ixg/ongf/onxgf du V4), lab/kodo12/O_core.pkl, lab/kodo12/XG_<src>.pkl (fin, onl, ipp, ipp_car, d_ipp, kluck, d_car).
2026 = saison en cours : cible = matchs suivants DEJA joues (verification seulement, jamais en entrainement)."""
import sys, os, time, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strange_lib import *
OUT = L + 'kodo12/'; os.makedirs(OUT, exist_ok=True)
Y = [int(a) for a in sys.argv[1:]] or list(range(2016, 2027))
t0 = time.time(); P = load_P()
PG = {s: load_pg(s) for s in XG_SRC}; PG = {k: v for k, v in PG.items() if v is not None}
print('sources xG presentes :', list(PG) or 'AUCUNE', '| P', len(P), 'lignes, saisons', P.season.min(), '-', P.season.max(), flush=True)
WC = {k: career_table(v, P) for k, v in PG.items()}
Pout = P
if 'v4' in PG: Pout = P.merge(PG['v4'][['pid', 'gameId', 'ixg', 'ongf', 'onxgf']], on=['pid', 'gameId'], how='left')
Pout.to_pickle(OUT + 'P.pkl')
O, XG = [], {k: [] for k in PG}
for y in Y:
    T = P[P.season == y][SKC].copy()
    if not len(T): print(y, 'aucun match'); continue
    C, Tf = feats_core(T, y, toily(P[P.season == y - 1]))
    # CORRECTION AUDIT 27 dec. (audit/strange) : univers d'origine (profx_regime/profx_signals + v6_stats) : joueur-saison avec >= 20 matchs (v6_stats : gp >= 20) et >= 10 matchs restants (N - n >= 10) ; 2026 inchange
    if y <= 2025: C = C[(C.N_tot >= int(os.environ.get('MIN_N', 20))) & (C.m >= int(os.environ.get('MIN_M', 10)))].copy()
    O.append(C.drop(columns=['ppg_car'], errors='ignore'))
    for k, pg in PG.items():
        X = add_xg(C[['pid', 'season', 'n', 'k']].copy(), Tf, pg, WC[k], y); XG[k].append(X[['pid', 'season', 'n'] + XG_COLS])
        cov = X.fin.notna().mean()
        if cov < .9: print(f'  ATTENTION {y} {k} : couverture xG {cov:.3f}', flush=True)
    print(y, 'situations', len(C), C.groupby('n').size().to_dict(), '| sans base v7.1', int(C.b_g.isna().sum()), f'{time.time()-t0:.0f}s', flush=True)
O = pd.concat(O, ignore_index=True)
drop = [c for c in O if c in ('t10', 'p10', 'rk_p', 'rk', 'rk_prev5', 'rk_all', 'N_tot', 'cumfp', 'totfp')]
O.drop(columns=drop).to_pickle(OUT + 'O_core.pkl')
for k, v in XG.items():
    X = pd.concat(v, ignore_index=True); X.to_pickle(OUT + f'XG_{k}.pkl'); print('XG', k, len(X), 'couverture fin', round(X.fin.notna().mean(), 4), 'ipp_car', round(X.ipp_car.notna().mean(), 4))
if 'mp' in PG and 'v4' in PG:
    a = pd.read_pickle(OUT + 'XG_mp.pkl').merge(pd.read_pickle(OUT + 'XG_v4.pkl'), on=['pid', 'season', 'n'], suffixes=('_mp', '_v4'))
    print('corr MP vs V4 :', {c: round(a[c + '_mp'].corr(a[c + '_v4']), 4) for c in XG_COLS})
print('O_core', len(O), 'lignes ; fini', f'{time.time()-t0:.0f}s')
