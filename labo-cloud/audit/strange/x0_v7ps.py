"""Etape « banc d'essai » 2/2 : reglage de la formule Strange (x0 par stat, base 100 % v7.1 par stat) puis tables OF9.
Pour chaque saison s (2018-2026) : reglage sur les saisons < s (descente par coordonnees, 2 passes) des K (attaquants), KD (defenseurs),
demi-vies H par stat (0 = pas de ponderation), exposant du role r et demi-vie du TOI recent rh. Critere : erreur moyenne |x0 - r_fp| x m.
Grilles : H dans HLS = (0, 60, 40, 30, 20, 15, 10) ; K, KD dans GK ; r dans (0 ; 0,25 ; 0,5 ; 0,75) ; rh dans (0, 20, 10).
Sorties : lab/kodo12/x0_v7ps.pkl {('v7.1 par stat', s): reglage}, lab/jan3/A_strange_prod/x0_prod.pkl {s: reglage},
lab/kodo12/OF5.pkl (O_core + X0h formule app + X0sh Strange chronologique + base_fp_h), lab/kodo12/OF9_<src>.pkl (2016-2025) et OF9_<src>_2026.pkl,
lab/kodo12/OF9_honnete.pkl (= OF9_mp si MoneyPuck present, sinon OF9_v4 ; nom attendu par les scripts recuperes).
Variables d'environnement : FORCE_FINAL=1 impose le reglage final connu (strange_lib.FINAL) pour 2026 s'il differe ; SKIP_TUNE=1 relit x0_prod.pkl."""
import sys, os, pickle, time, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strange_lib import *
K12 = L + 'kodo12/'; AD = L + 'jan3/A_strange_prod/'; os.makedirs(AD, exist_ok=True)
GK = (0.25, 0.5, 1, 1.5, 2, 3, 5)
O_all = pd.read_pickle(K12 + 'O_core.pkl'); O = O_all[(O_all.season <= 2025)].reset_index(drop=True)
X = lambda b, D=O: x0row(D, b).values
def tune(mask, hls=HLS, rhs=(0, 20, 10)):
    b = dict(K={c: 1 for c in ST}, KD={c: 1 for c in ST}, H={c: 0 for c in ST}, r=0.5, rh=rhs[0])
    f = lambda b: err(X(b), O, mask); cur = f(b)
    for it in range(2):
        for c in ST:
            for h in hls:
                b2 = {**b, 'H': {**b['H'], c: h}}; e = f(b2)
                if e < cur - 1e-6: b, cur = b2, e
            for km in GK:
                for kk in ('K', 'KD'):
                    b2 = {**b, kk: {**b[kk], c: km}}; e = f(b2)
                    if e < cur - 1e-6: b, cur = b2, e
        for r in (0, .25, .5, .75):
            for rh in rhs:
                b2 = {**b, 'r': r, 'rh': rh}; e = f(b2)
                if e < cur - 1e-6: b, cur = b2, e
    return b
t0 = time.time()
if os.environ.get('SKIP_TUNE') and os.path.exists(AD + 'x0_prod.pkl'): chs = pickle.load(open(AD + 'x0_prod.pkl', 'rb')); print('reglages relus')
else:
    chs = {}
    for s in range(2018, 2027):
        chs[s] = tune((O.season < s).values); print(s, 'regle sur 2016 -', s - 1, f'{time.time()-t0:.0f}s', flush=True)
same = lambda a, b: all(a[k] == b[k] for k in ('K', 'KD', 'H', 'r', 'rh'))
print('\nreglage 2026-27 (2016-2025) vs reglage final attendu :', 'IDENTIQUE' if same(chs[2026], FINAL) else 'DIFFERENT')
for nm in ('K', 'KD', 'H'): print(' ', nm, ' '.join(f"{c}:{chs[2026][nm][c]}" + ('' if chs[2026][nm][c] == FINAL[nm][c] else f"(attendu {FINAL[nm][c]})") for c in ST))
print('  r', chs[2026]['r'], '(attendu 0.5) | rh', chs[2026]['rh'], '(attendu 10)')
if os.environ.get('FORCE_FINAL') and not same(chs[2026], FINAL): chs[2026] = {k: (dict(v) if isinstance(v, dict) else v) for k, v in FINAL.items()}; print('  -> FORCE_FINAL : reglage final impose pour 2026')
pickle.dump(chs, open(AD + 'x0_prod.pkl', 'wb')); pickle.dump({('v7.1 par stat', s): b for s, b in chs.items()}, open(K12 + 'x0_v7ps.pkl', 'wb'))
print('\nerreur par saison : formule app | reglage 2025 | reglage 2026 (final ; in-sample avant 2026) | final attendu')
for s in range(2016, 2026):
    m_ = (O.season == s).values; print(' ', s, *(round(err(X(b), O, m_), 3) for b in (APP, chs[2025], chs[2026], FINAL)))
allm = np.ones(len(O), bool); print('  toutes', *(round(err(X(b), O, allm), 3) for b in (APP, chs[2025], chs[2026], FINAL)))
# colonnes X0h (formule app) et X0sh (Strange chronologique : saison s reglee sur < s ; 2016-2017 -> reglage 2018)
O_all['X0h'] = x0row(O_all, APP).values; O_all['X0sh'] = np.nan
for s in sorted(O_all.season.unique()):
    m_ = (O_all.season == s).values; O_all.loc[m_, 'X0sh'] = x0row(O_all[m_], chs[min(max(s, 2018), 2026)]).values
O_all.to_pickle(K12 + 'OF5.pkl')
KEEP = ['pid', 'season', 'n', 'k', 'grp', 'team', 'gameId', 'gameDate', 'next_date', 'F', 'r_fp', 'm', 'X0h', 'X0sh', 'base_fp_h', 'o_fp', 'toi_ly', 'o_toi'] + \
       ['b_' + c for c in ST] + ['o_' + c for c in ST] + ['r_' + c for c in ST] + ['merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']
done = []
for src in XG_SRC:
    f = K12 + f'XG_{src}.pkl'
    if not os.path.exists(f): continue
    Q = O_all[KEEP].merge(pd.read_pickle(f), on=['pid', 'season', 'n'], how='left')
    Q[Q.season <= 2025].reset_index(drop=True).to_pickle(K12 + f'OF9_{src}.pkl'); Q[Q.season == 2026].reset_index(drop=True).to_pickle(K12 + f'OF9_{src}_2026.pkl'); done.append(src)
    print('OF9', src, int((Q.season <= 2025).sum()), 'lignes 2016-2025 ;', int((Q.season == 2026).sum()), 'lignes 2026')
if done:
    src = 'mp' if 'mp' in done else done[0]; pd.read_pickle(K12 + f'OF9_{src}.pkl').to_pickle(K12 + 'OF9_honnete.pkl'); print('OF9_honnete.pkl = OF9_' + src)
print('fini', f'{time.time()-t0:.0f}s')
