"""Resultats de reference du banc d'essai (2018-2025, chronologique) pour chaque source xG presente (MP = MoneyPuck, v4 = xG V4).
A retrouver (audit du 3 janv.) : Strange 14,452 (MP) / 14,442 (V4) ; Xavier + xG 14,621 (MP) ; formule app 14,764.
Sortie : lab/chaine_resultats/strange_eval.txt (+ .pkl des predictions). Comparaisons appariees, IC par tirage de joueurs, saisons gagnees."""
import sys, os, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strange_lib import *; from famtest import famtest, boot
RD = L + 'chaine_resultats/'; os.makedirs(RD, exist_ok=True); lines = []
def P(*a): s = ' '.join(map(str, a)); print(s, flush=True); lines.append(s)
REF = {('app', None): 14.764, ('xavier', 'mp'): 14.621, ('strange', 'mp'): 14.452, ('strange', 'v4'): 14.442}
res = {}
for src in XG_SRC:
    f = L + f'kodo12/OF9_{src}.pkl'
    if not os.path.exists(f): P('source', src, 'absente'); continue
    Q = pd.read_pickle(f)
    _, RX = famtest(Q, ['fin', 'onl'], f'Xavier + xG {src}', base=['X0h', 'base_fp_h', 'o_fp', 'n', 'F'], x0='X0h')
    _, RS = famtest(Q, NEW, f'Strange {src}', base=['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl'], x0='X0sh')
    res[src] = (RX, RS)
k = ['pid', 'season', 'n']
P('\n=== Resultats de reference (erreur = moyenne |prediction - FP/match du reste| x matchs restants, 2018-2025) ===')
for src, (RX, RS) in res.items():
    eA = ((RX.X0h - RX.r_fp).abs() * RX.m).mean(); eFS = ((RS.X0sh - RS.r_fp).abs() * RS.m).mean()
    eX = ((RX.rF - RX.r_fp).abs() * RX.m).mean(); eS = ((RS.rF - RS.r_fp).abs() * RS.m).mean()
    P(f'{src:3s} : formule app {eA:.3f} (ref {REF[("app", None)]}) | formule Strange seule {eFS:.3f} | Xavier + xG {eX:.3f}' + (f' (ref {REF[("xavier", src)]})' if ("xavier", src) in REF else '') +
      f' | Strange {eS:.3f}' + (f' (ref {REF[("strange", src)]})' if ("strange", src) in REF else '') + f' | lignes {len(RS)}')
    m = RX[k + ['rF', 'r_fp', 'm']].merge(RS[k + ['rF']], on=k, suffixes=('_x', '_s')); d = ((m.rF_s - m.r_fp).abs() - (m.rF_x - m.r_fp).abs()).values * m.m.values
    lo, hi = boot(d, m.pid.values, 1000); ws = sum(d[m.season.values == s].mean() < 0 for s in sorted(m.season.unique()))
    P(f'      Strange - Xavier : {d.mean():+.3f} [{lo:+.3f} ; {hi:+.3f}] saisons gagnees {ws}/{m.season.nunique()}  (audit : -0,169 [-0,229 ; -0,107], 7/8 avec MP)')
if len(res) == 2:
    for i, nm in ((0, 'Xavier + xG'), (1, 'Strange')):
        a, b = res['mp'][i], res['v4'][i]; m = a[k + ['rF', 'r_fp', 'm']].merge(b[k + ['rF']], on=k, suffixes=('_a', '_b'))
        d = ((m.rF_b - m.r_fp).abs() - (m.rF_a - m.r_fp).abs()).values * m.m.values; lo, hi = boot(d, m.pid.values, 1000)
        P(f'{nm:12s} V4 - MP : {d.mean():+.4f} [{lo:+.4f} ; {hi:+.4f}] (n={len(m)}) ; attendu Strange : egalite (14,442 vs 14,452)')
    a = res['mp'][1][k + ['rF', 'r_fp', 'm']].rename(columns={'rF': 'rF_mp'}).merge(res['v4'][1][k + ['rF']].rename(columns={'rF': 'rF_v4'}), on=k)
    P('Strange erreur par saison :'); P(pd.DataFrame({s: ((a['rF_' + s] - a.r_fp).abs() * a.m).groupby(a.season).mean() for s in ('mp', 'v4')}).round(3).to_string())
pickle.dump(res, open(RD + 'strange_eval.pkl', 'wb')); open(RD + 'strange_eval.txt', 'w').write('\n'.join(lines) + '\n')
