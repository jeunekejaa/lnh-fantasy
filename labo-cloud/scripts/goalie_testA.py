"""G4 test A : mieux repérer les nouveaux n° 1. Validation chronologique stricte (2016-17 à 2025-26). FP par départ identiques partout.
Toutes les versions : départs prédits par des arbres, puis répartis dans l'équipe (somme ≈ 97 % des matchs), comme G4.
G4-0 : variables actuelles · G4-1 : + héritier (poste libéré ET le plus expérimenté qui reste) · G4-2 : + expérience et qualité relative
G4-3 : + arrivée dans l'équipe et écart avec le principal rival. Groupes jugés définis avec l'information d'avant la saison."""
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
src = open('/home/claude/scripts/goalie_v6.py').read(); exec(src[:src.index('out = []')])
# --- nouvelles variables (connues avant la saison)
X['team_ly'] = [S[(S.season == s - 1) & (S.gid == g)].team_last.iloc[0] if len(S[(S.season == s - 1) & (S.gid == g)]) else None for s, g in zip(X.season, X.gid)]
X['arrived'] = ((X.team_ly.notna()) & (X.team_ly != X.team)).astype(int)
X['car_rank'] = X.groupby(['season', 'team']).car.rank(ascending=False, method='min')
X['heir'] = ((X.vacant == 1) & (X.car_rank == 1)).astype(int)
X['heir2'] = ((X.vacant == 1) & (X.rank1 == 1)).astype(int)
X['sv_rel'] = X.sv1 - X.groupby(['season', 'team']).sv1.transform('mean')
X['car_share'] = X.car / X.groupby(['season', 'team']).car.transform('sum').replace(0, np.nan)
X['gap_rival'] = X.gs1.fillna(0) - X.groupby(['season', 'team']).gs1.transform(lambda v: v.fillna(0).max())
X.loc[X.rank1 == 1, 'gap_rival'] = X.gs1.fillna(0) - X.rival_best
V = {'G4-0': FEAT, 'G4-1': FEAT + ['heir', 'heir2'], 'G4-2': FEAT + ['heir', 'heir2', 'car_rank', 'car_share', 'sv_rel'],
     'G4-3': FEAT + ['heir', 'heir2', 'car_rank', 'car_share', 'sv_rel', 'arrived', 'gap_rival']}
out = []
for s in range(2016, 2026):
    tr = X[(X.season < s) & (X.season != 2012)]; te = X[X.season == s].copy()
    lg = tr[tr.season >= s - 3].fp.sum() / tr[tr.season >= s - 3].gs.sum()
    tnum = sum(te[f'fps{k}'].fillna(0) * te[f'n{k}'] * wk for k, wk in zip((1, 2, 3), w)); tden = sum(te[f'n{k}'] * wk for k, wk in zip((1, 2, 3), w))
    te['fps_p'] = (tnum + 25 * lg) / (tden + 25)
    for v, fs in V.items():
        m = HGB(max_iter=300, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=30, random_state=0); m.fit(tr[fs], tr.gs / tr.G)
        p = np.clip(m.predict(te[fs]), 0, 1) * te.G; tot = te.assign(p=p).groupby('team').p.transform('sum')
        te['st_' + v] = np.clip(p * te.G * .97 / tot, 0, te.G); te['fp_' + v] = te['st_' + v] * te.fps_p
    out.append(te)
R = pd.concat(out, ignore_index=True)
R['sit'] = np.where((R.vacant == 1) & (R.n1 < 50), 'poste libéré (pas l\'ancien n° 1)', np.where((R.arrived == 0) & (R.rank1 == 1) & (R.n1 < 40), 'promotion interne possible',
           np.where(R.gap_rival.abs() <= 10, 'concurrence serrée (±10 départs)', 'autres')))
VS = list(V); mae = lambda d, c: (d[c] - d.gs).abs().mean(); maef = lambda d, c: (d[c] - d.fp).abs().mean()
print('gardiens-saisons :', len(R))
print('\n=== Départs : erreur moyenne ===')
print(f'{"":40s}' + ''.join(f'{v:>9s}' for v in VS))
for lab, d in [('tous', R)] + list(R.groupby('sit')): print(f'{lab:40s}' + ''.join(f'{mae(d, "st_" + v):9.2f}' for v in VS) + f'   n={len(d)}')
print('\n=== FP de la saison : erreur moyenne ===')
for lab, d in [('tous', R)] + list(R.groupby('sit')): print(f'{lab:40s}' + ''.join(f'{maef(d, "fp_" + v):9.1f}' for v in VS))
print('\nSaisons gagnées contre G4-0 (FP) :', {v: int(R.groupby('season').apply(lambda d: maef(d, 'fp_' + v) < maef(d, 'fp_G4-0')).sum()) for v in VS[1:]})
# le test révélateur : gardiens projetés à moins de 30 départs (G4-0) qui en ont fait 50 et plus
x = R[(R['st_G4-0'] < 30) & (R.gs >= 50)]
print(f'\nGardiens projetés < 30 départs par G4-0 qui en ont fait 50+ : {len(x)}')
print(x[['season', 'name', 'team', 'n1', 'vacant', 'heir', 'arrived', 'gs'] + ['st_' + v for v in VS]].round(0).to_string())
for v in VS: print(f'  {v} : départs prévus en moyenne pour eux {x["st_" + v].mean():.0f} · repérés (≥ 40 prévus) {int((x["st_" + v] >= 40).sum())}/{len(x)}')
y = R[R['st_G4-3'] >= 40]; z = R[R['st_G4-0'] >= 40]
print(f'  fausses alertes (prévus ≥ 40, réels < 25) : G4-0 {int((z.gs < 25).sum())}/{len(z)} · G4-3 {int((y.gs < 25).sum())}/{len(y)}')
R.to_pickle('/home/claude/lab/goalie_testA.pkl')
