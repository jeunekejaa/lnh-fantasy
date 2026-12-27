# Idée Kodo 02 : test des coéquipiers dans Doctor Strange (famille ajoutée à Strange complet), chronologique strict 2018-2025.
import numpy as np, pandas as pd, sys
sys.path.insert(0, '/home/claude/scripts'); from famtest import famtest
L = '/home/claude/lab/'; OUT = L + 'kodo_idees/02_coequipiers/'
Q = pd.read_pickle(L + 'kodo12/OF9_honnete.pkl'); F = pd.read_pickle(OUT + 'tm_feat.pkl')
Q = Q.merge(F, on=['pid', 'season', 'n'], how='left')
print('couverture tm_q', Q.tm_q.notna().mean().round(3), '| tm_d5', Q.tm_d5.notna().mean().round(3))
# 1) est-ce la même chose que qoc (qualité des adversaires) ou lm (compagnons du dernier match, toutes situations) ?
C = Q[['tm_q', 'tm_q5', 'tm_rel5', 'tm_all', 'tm_d5', 'qoc', 'lm_last', 'lm_avg', 'd_lm', 'base_fp_h', 'r_fp']].corr().round(2)
print(C[['qoc', 'lm_avg', 'lm_last', 'd_lm', 'base_fp_h', 'r_fp']].to_string())
BASE = ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl']
NEW = ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']
SB = BASE + NEW
FULL = ['tm_q', 'tm_q5', 'tm_d5', 'tm_new', 'tm_rel', 'tm_rel5', 'tm_star5', 'tm_all', 'tm_all5', 'tm_p60', 'tm_sh', 'tm_unk']
CORE = ['tm_q', 'tm_rel5', 'tm_d5', 'tm_new']
LM = ['lm_last', 'lm_avg', 'd_lm']
tgt = sys.argv[1] if len(sys.argv) > 1 else 'fp'
if tgt == 'fp':
    res = {}
    for lab, fam in [('coequipiers complet (12)', FULL), ('coequipiers noyau (4)', CORE), ('lm existant (dernier match)', LM), ('coequipiers + lm', FULL + LM)]:
        r, R = famtest(Q, fam, lab, base=SB, x0='X0sh'); res[lab] = r
        if lab.startswith('coequipiers complet'):
            e = ((R.rB - R.r_fp).abs() * R.m).mean(); print('   Strange complet (référence ridge) erreur', round(e, 3), '| + famille', round(((R.rF - R.r_fp).abs() * R.m).mean(), 3))
            for g in ('F', 'D'):
                mm = (R.grp == g).values; d = ((R.rF - R.r_fp).abs() - (R.rB - R.r_fp).abs()).values * R.m.values
                print(f'     {g}: {d[mm].mean():+.4f} (n={mm.sum()})')
            for s in sorted(R.season.unique()):
                mm = R.season.values == s; d = ((R.rF - R.r_fp).abs() - (R.rB - R.r_fp).abs()).values * R.m.values
                print(f'     {s}: {d[mm].mean():+.4f}')
else:
    # passes / points seulement (cible reste de saison par match), x0 = Xavier par stat
    Q['r_pts'] = Q.r_g + Q.r_a; Q['X0_pts'] = Q.X0_g + Q.X0_a
    for t, x0 in (('r_a', 'X0_a'), ('r_pts', 'X0_pts')):
        b = ['X0sh', x0, 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl', 'b_a', 'b_g'] + NEW
        for lab, fam in [('coequipiers complet', FULL), ('coequipiers noyau', CORE)]:
            famtest(Q, fam, f'{t} {lab}', base=b, x0=x0, target=t)
