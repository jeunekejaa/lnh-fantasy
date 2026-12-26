"""v7.1 + rôle en AN, validation chronologique stricte : une correction (ridge) des résidus stricts de v7.1, apprise seulement sur les saisons précédentes.
Variables connues avant la saison : part du temps d'AN de l'équipe l'an passé (et il y a 2 ans), part des points en AN de l'équipe, rang en AN dans l'équipe (1re unité ≈ top 5),
temps d'AN laissé vacant par les départs de son équipe, son rang parmi ceux qui restent (« prochain en ligne »), changement d'équipe.
P0 = v7.1 · P1 = + part et rang en AN · P2 = + postes d'AN libérés · P3 = tout. Saisons jugées 2018-19 à 2025-26 (apprentissage dès 2016-17)."""
import glob, numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
A = pd.read_pickle('/home/claude/lab/strict_all.pkl')
C = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/strict_c1_parts/*.pkl'))], ignore_index=True)[['season', 'pid', 'v7c']]
A = A.merge(C, on=['season', 'pid'], how='left'); A['v71'] = A.v7c.fillna(A.v7)
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); sk = sk[sk.season.between(2013, 2025)]
pp = sk.groupby(['season', 'pid']).agg(team=('team', 'last'), pptoi=('pptoi', 'sum'), ppp=('ppp', 'sum'), gp=('gameId', 'size')).reset_index()
tt = sk.groupby(['season', 'team', 'gameId']).agg(tpp=('tpp', 'first'), tppp=('ppp', 'sum')).groupby(['season', 'team']).agg(tpp=('tpp', 'sum'), tppp=('tppp', 'sum')).reset_index()
pp = pp.merge(tt, on=['season', 'team']); pp['ppsh'] = pp.pptoi / pp.tpp; pp['pppsh'] = pp.ppp / pp.tppp.clip(lower=1)
pp.loc[pp.gp < 20, ['ppsh', 'pppsh']] = np.nan
pp['pprank'] = pp.groupby(['season', 'team']).ppsh.rank(ascending=False)
first = sk.sort_values('gameDate').groupby(['season', 'pid']).team.first().rename('team_now').reset_index()
L = pp[['season', 'pid', 'team', 'ppsh', 'pppsh', 'pprank']].copy(); L['season'] += 1; L = L.rename(columns={'team': 'team_ly', 'ppsh': 'ppsh1', 'pppsh': 'pppsh1', 'pprank': 'pprank1'})
L2 = pp[['season', 'pid', 'ppsh']].copy(); L2['season'] += 2; L2 = L2.rename(columns={'ppsh': 'ppsh2'})
X = A.merge(L, on=['season', 'pid'], how='left').merge(L2, on=['season', 'pid'], how='left').merge(first, on=['season', 'pid'], how='left')
# temps d'AN libéré : joueurs de l'équipe l'an passé qui n'y sont plus (équipe du 1er match de cette saison, ou absents)
Lf = L.merge(first, on=['season', 'pid'], how='left'); Lf['left'] = Lf.team_now.isna() | (Lf.team_now != Lf.team_ly)
vac = Lf[Lf.left].groupby(['season', 'team_ly']).ppsh1.sum().rename('vacated').reset_index().rename(columns={'team_ly': 'team_now'})
X = X.merge(vac, on=['season', 'team_now'], how='left'); X['vacated'] = X.vacated.fillna(0)
stay = Lf[~Lf.left].copy(); stay['stay_rank'] = stay.groupby(['season', 'team_now']).ppsh1.rank(ascending=False)
X = X.merge(stay[['season', 'pid', 'stay_rank']], on=['season', 'pid'], how='left')
X['moved_pp'] = ((X.team_ly.notna()) & (X.team_now != X.team_ly)).astype(int)
X['next_in_line'] = ((X.stay_rank >= 4) & (X.stay_rank <= 8)).astype(float) * X.vacated
X['pp1'] = (X.pprank1 <= 5).astype(float); X['d_ppsh'] = X.ppsh1 - X.ppsh2; X['F'] = (X.grp == 'F').astype(int)
X['res'] = X.fpg - X.v71
CTX = ['v71', 'F']; P1 = ['ppsh1', 'pppsh1', 'pprank1', 'pp1', 'd_ppsh']; P2 = ['vacated', 'stay_rank', 'next_in_line', 'moved_pp']
V = {'P1': CTX + P1, 'P2': CTX + P2, 'P3': CTX + P1 + P2, 'PC': CTX}
out = []
for s in range(2018, 2026):
    tr = X[(X.season < s) & (X.gp >= 10)]; te = X[X.season == s].copy(); te['P0'] = te.v71
    for v, cols in V.items():
        m = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=100)); m.fit(tr[cols], tr.res, ridge__sample_weight=tr.gp)
        te[v] = te.v71 + m.predict(te[cols])
    out.append(te)
R = pd.concat(out, ignore_index=True); R = R[R.gp >= 1]; R.to_pickle('/home/claude/lab/v71_pp.pkl')
VS = ['P0', 'PC', 'P1', 'P2', 'P3']
mae = lambda d, v: np.average((d[v] - d.fpg).abs(), weights=d.gp)
tot = lambda d, v: ((d[v] - d.fpg).abs() * d.gp).mean()
print(f'joueurs-saisons : {len(R)}\n{"":34s}' + ''.join(f'{v:>9s}' for v in VS))
print(f'{"MAE FP/match (pond. matchs)":34s}' + ''.join(f'{mae(R, v):9.4f}' for v in VS))
print(f'{"erreur FP totaux":34s}' + ''.join(f'{tot(R, v):9.2f}' for v in VS))
for lab, m in [('1re unité l\'an passé (top 5)', R.pp1 == 1), ('postes d\'AN libérés ≥ 0,5', R.vacated >= .5), ('prochain en ligne (rang 4-8, libéré ≥ 0,5)', R.next_in_line >= .5),
               ('a changé d\'équipe', R.moved_pp == 1), ('part d\'AN en hausse (+0,1)', R.d_ppsh >= .1), ('top 100 v7.1', R.groupby('season').v71.rank(ascending=False) <= 100)]:
    d = R[m]; print(f'  {lab:32s}' + ''.join(f'{mae(d, v):9.4f}' for v in VS) + f'  n={len(d)}  biais P0 {np.average(d.P0 - d.fpg, weights=d.gp):+.3f}')
for v in VS[1:]:
    w = sum(mae(d, v) < mae(d, 'P0') for _, d in R.groupby('season')); wc = sum(mae(d, v) < mae(d, 'PC') for _, d in R.groupby('season'))
    rng = np.random.default_rng(0); by = R.groupby('season').apply(lambda d: mae(d, v) - mae(d, 'P0'))
    bb = [by.values[rng.integers(0, len(by), len(by))].mean() for _ in range(5000)]
    print(f'  {v} : bat P0 {w}/8 · bat PC {wc}/8 · écart {by.mean():+.4f} [IC {np.percentile(bb, 2.5):+.4f} ; {np.percentile(bb, 97.5):+.4f}]')
