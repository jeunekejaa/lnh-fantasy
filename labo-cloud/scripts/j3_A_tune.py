# j3 (A_strange_prod) 1-2 : re-reglage de la formule de Doctor Strange (methode x0_v7ps.py, base 100 % v7.1 par stat)
# en INCLUANT 2025-26 (reglage final pour 2026-27), puis corrections ridge sur 2018-2025 avec xG v3 (fin, onl, ipp... recalcules comme xgv3_strange.py).
# Ne modifie aucun fichier existant ; sorties dans lab/jan3/A_strange_prod/.
import numpy as np, pandas as pd, pickle, glob, sys
OUTD = '/home/claude/lab/jan3/A_strange_prod/'
src = open('/home/claude/scripts/x0_v7ps.py').read().split("res = []; chs = {}")[0]
exec(src)                                   # O (OF5), P, RC, x0(), err(), tune(), B6/B7, set_base()
set_base(B7, 1.0)
old = pickle.load(open(L + 'kodo12/x0_v7ps.pkl', 'rb'))
chs = {}
for s in range(2018, 2027):
    chs[s] = tune((O.season < s).values)
    o = old.get(('v7.1 par stat', s)); same = (o is not None) and all(o[k] == chs[s][k] for k in ('K', 'KD', 'H', 'r', 'rh'))
    print(s, 'entraine sur', 2016, '-', s - 1, '| identique au reglage stocke :', same if o is not None else 'n/a', flush=True)
pickle.dump(chs, open(OUTD + 'x0_prod.pkl', 'wb'))
X = lambda b: x0(b['K'], b['KD'], b['H'], b['r'], b['rh'], 0)
app = dict(K={c: 1 for c in ST}, KD={c: 1 for c in ST}, H={c: 0 for c in ST}, r=0.5, rh=0)
print('\nreglage 2025 actuel (2016-2024) vs final (2016-2025) :')
for nm in ('K', 'KD', 'H'): print(' ', nm, ' '.join(f"{c}:{chs[2025][nm][c]}->{chs[2026][nm][c]}" for c in ST))
print('  role r', chs[2025]['r'], '->', chs[2026]['r'], '| demi-vie role', chs[2025]['rh'], '->', chs[2026]['rh'])
print('erreur par saison (in-sample pour le final) : app | reglage 2025 | final')
for s in range(2016, 2026):
    m_ = (O.season == s).values; print(' ', s, round(err(X(app), m_), 3), round(err(X(chs[2025]), m_), 3), round(err(X(chs[2026]), m_), 3))
allm = np.ones(len(O), bool); print('  toutes', round(err(X(app), allm), 3), round(err(X(chs[2025]), allm), 3), round(err(X(chs[2026]), allm), 3))
# ---- colonnes X0h (formule app) et X0sh (Strange chronologique : saison s reglee sur < s)
O['X0h'] = X(app); O['X0sh'] = np.nan
for s in range(2016, 2026):
    m_ = (O.season == s).values; O.loc[m_, 'X0sh'] = X(chs[max(s, 2018)])[m_]
O['base_fp_h'] = sum(SC[c] * O['b_' + c] for c in ST)
Q0 = pd.read_pickle(L + 'kodo12/OF9_honnete.pkl')
mm = Q0[['pid', 'season', 'n', 'X0sh', 'X0h']].merge(O[['pid', 'season', 'n', 'X0sh', 'X0h']], on=['pid', 'season', 'n'])
print('controle X0sh vs OF9_honnete : ecart max', float((mm.X0sh_x - mm.X0sh_y).abs().max()), '| X0h', float((mm.X0h_x - mm.X0h_y).abs().max()))
Q = Q0.drop(columns=['X0sh', 'X0h', 'base_fp_h']).merge(O[['pid', 'season', 'n', 'X0sh', 'X0h', 'base_fp_h']], on=['pid', 'season', 'n'])
# ---- xG v3 : meme reconstruction que xgv3_strange.py (build)
bsrc = open('/home/claude/scripts/xgv3_strange.py').read()
bsrc = bsrc[bsrc.index('P0 = '):bsrc.index("Qv1, pg1 = build")]
exec(bsrc)
Qv3, pg3 = build(L + 'xg_v3/player_games.pkl', 'v3')
Qv3.to_pickle(OUTD + 'Q_v3_train.pkl')
# ---- verification chronologique (reproduit xgv3_strange : Strange v3 14,443 ; Xavier + xG v3 14,608)
sys.path.insert(0, '/home/claude/scripts'); from famtest import famtest, mk
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
NEW = ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']
BX = ['X0h', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl']; BS = ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl'] + NEW
_, RX = famtest(Qv3, ['fin', 'onl'], 'Xavier + xG v3', base=['X0h', 'base_fp_h', 'o_fp', 'n', 'F'], x0='X0h')
_, RS = famtest(Qv3, NEW, 'Strange v3', base=BX[:0] + ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl'], x0='X0sh')
eA = ((RX.X0h - RX.r_fp).abs() * RX.m).values; eX = ((RX.rF - RX.r_fp).abs() * RX.m).values; eS = ((RS.rF - RS.r_fp).abs() * RS.m).values
print('chronologique 2018-2025 : formule app %.3f | Xavier + xG v3 %.3f | Strange v3 %.3f' % (eA.mean(), eX.mean(), eS.mean()))
# ---- corrections FINALES pour 2026-27 : ridge entraine sur 2018-2025
tr = Qv3[Qv3.season.between(2018, 2025) & Qv3.r_fp.notna()]
FIN = {}
for nm, cols, x0c in (('strange', BS, 'X0sh'), ('xavier', BX, 'X0h')):
    pipe = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50))
    pipe.fit(mk(tr, cols), tr.r_fp - tr[x0c], ridge__sample_weight=tr.m); FIN[nm] = (pipe, cols, x0c)
    print(nm, 'ridge final : lignes', len(tr), 'saisons', sorted(tr.season.unique()))
# meme chose avec 2016-2025 (sensibilite)
tr2 = Qv3[Qv3.r_fp.notna()]
for nm, cols, x0c in (('strange_1625', BS, 'X0sh'), ('xavier_1625', BX, 'X0h')):
    pipe = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50)); pipe.fit(mk(tr2, cols), tr2.r_fp - tr2[x0c], ridge__sample_weight=tr2.m); FIN[nm] = (pipe, cols, x0c)
# ridge "2025" (version actuelle = entrainee sur < 2025) pour comparer sur 2026-27
tr3 = Qv3[(Qv3.season < 2025) & Qv3.r_fp.notna()]
for nm, cols, x0c in (('strange_old', BS, 'X0sh'), ('xavier_old', BX, 'X0h')):
    pipe = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50)); pipe.fit(mk(tr3, cols), tr3.r_fp - tr3[x0c], ridge__sample_weight=tr3.m); FIN[nm] = (pipe, cols, x0c)
pickle.dump(FIN, open(OUTD + 'ridge_prod.pkl', 'wb'))
O[['pid', 'season', 'n', 'toi_ly', 'X0h', 'X0sh'] + ['b_' + c for c in ST]].to_pickle(OUTD + 'O_cols.pkl')
print('ok')
