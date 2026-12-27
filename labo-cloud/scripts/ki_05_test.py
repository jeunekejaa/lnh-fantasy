# Idee 05 : tests dans Strange (famtest) -- remplacement des variables de chance actuelles et ajout des nouvelles.
import numpy as np, pandas as pd, sys
sys.path.insert(0, '/home/claude/scripts'); from famtest import famtest
L = '/home/claude/lab/'; OUT = L + 'kodo_idees/05_chance_normes/'
Q = pd.read_pickle(L + 'kodo12/OF9_honnete.pkl'); F = pd.read_pickle(OUT + 'feat.pkl')
Q = Q.merge(F, on=['pid', 'season', 'n'], how='left')
Q['tot_luck'] = Q.lk_ipp + Q.ipp_reg * Q.onl            # chance totale en points/match : IPP + sur glace (buts pour - xG pour, ponderes par part habituelle)
Q['tot_fp'] = 3 * Q.lk_sh + 2 * Q.lk_a                    # chance ponderee fantasy (buts vs % tir regresse, passes vs part regressee)
print('couverture nouvelles variables', Q[['lk_ipp', 'lk_ipp_es', 'lk_sh']].notna().mean().round(3).to_dict(), '| kluck', round(Q.kluck.notna().mean(), 3))
print('corr kluck vs -lk_ipp', round(Q.kluck.corr(-Q.lk_ipp), 3), '| d_ipp vs d_ipp_reg', round(Q.d_ipp.corr(Q.d_ipp_reg), 3))
SB = ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl']
NEW = ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']
KEEP = [c for c in NEW if c not in ('ipp_car', 'd_ipp', 'kluck')]
def paired(Ra, Rb, lab, col='rF'):
    ea = ((Ra[col] - Ra.r_fp).abs() * Ra.m).values; eb = ((Rb[col] - Rb.r_fp).abs() * Rb.m).values; d = eb - ea
    rng = np.random.default_rng(0); grp = [i.values for _, i in Ra.groupby('pid').groups.items()]
    dd = [d[np.concatenate([grp[j] for j in rng.integers(0, len(grp), len(grp))])].mean() for _ in range(600)]
    w = sum(d[Ra.season.values == s].mean() < 0 for s in sorted(Ra.season.unique()))
    print(f'  {lab:44s} {"ridge" if col=="rF" else "arbres"} : ref {ea.mean():.3f} -> {eb.mean():.3f}  delta {d.mean():+.4f} [{np.percentile(dd,2.5):+.4f};{np.percentile(dd,97.5):+.4f}] saisons {w}/{Ra.season.nunique()}', flush=True)
    return d.mean()
print('--- reference ---'); _, R0 = famtest(Q, NEW, 'Strange actuel (reference)', base=SB, x0='X0sh')
print('--- remplacement (famtest : B = base sans chance-IPP, F = avec la version testee) ---')
REP = {'R1 carriere regressee toutes sit.': ['ipp_reg', 'd_ipp_reg', 'lk_ipp'],
       'R2 forces egales regressee': ['ipp_es_reg', 'lk_ipp_es'],
       'R3 R1 + R2': ['ipp_reg', 'd_ipp_reg', 'lk_ipp', 'ipp_es_reg', 'lk_ipp_es'],
       'R4 R1 + %tir + passes + total': ['ipp_reg', 'd_ipp_reg', 'lk_ipp', 'lk_sh', 'lk_a', 'tot_luck', 'tot_fp']}
RR = {}
for k, v in REP.items():
    _, RR[k] = famtest(Q, KEEP + v, k, base=SB, x0='X0sh')
    paired(R0, RR[k], k + ' vs actuel'); paired(R0, RR[k], k + ' vs actuel', col='hF')
print('--- ajout a Strange complet (B = Strange actuel, F = + famille ; placebo = famille brassee) ---')
ADD = {'A1 chance IPP regressee (toutes sit.)': ['ipp_reg', 'lk_ipp', 'd_ipp_reg'],
       'A2 chance IPP forces egales': ['ipp_es_reg', 'lk_ipp_es'],
       'A3 chance % de tir (vs carriere regressee)': ['sh_reg', 'lk_sh'],
       'A4 chance de passes': ['ar_reg', 'lk_a'],
       'A5 chance totale (pts + FP)': ['tot_luck', 'tot_fp'],
       'A6 tout': ['ipp_reg', 'lk_ipp', 'd_ipp_reg', 'ipp_es_reg', 'lk_ipp_es', 'sh_reg', 'lk_sh', 'ar_reg', 'lk_a', 'tot_luck', 'tot_fp', 'ipp_vs_nrm']}
for k, v in ADD.items(): famtest(Q, v, k, base=SB + NEW, x0='X0sh')
