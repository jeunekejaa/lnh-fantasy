"""Détection en saison des nouveaux n° 1. Pour chaque équipe et chaque point de contrôle (10, 20, 30, 40, 50 matchs d'équipe),
on prédit la part des départs restants de chaque gardien. Validation chronologique stricte 2017-18 à 2025-26 (apprentissage sur les saisons d'avant, dès 2016-17).
D0 = mélange (k·part G5 d'avant-saison + c·part observée)/(k + c), k appris · D1 = modèle avec part récente (5, 10, 15 derniers matchs), tendance,
série de départs consécutifs, écart d'efficacité avec le rival, repos du titulaire. Parts renormalisées dans l'équipe."""
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
gl = pd.read_pickle('/home/claude/lab/gl.pkl'); gl = gl[gl.season.between(2016, 2025)]
P = pd.read_pickle('/home/claude/lab/goalie_testA.pkl')[['season', 'gid', 'team', 'G', 'st_G4-2', 'n1']].rename(columns={'st_G4-2': 'pre'})
st = gl[gl.gamesStarted == 1].sort_values(['season', 'team', 'gameDate', 'gameId']).copy()
st['j'] = st.groupby(['season', 'team']).cumcount() + 1; st['sv'] = st.saves; st['sa'] = st.shotsAgainst
rows = []
for (s, t), d in st.groupby(['season', 't' if False else 'team']):
    Gt = len(d); seq = d.gid.values; sv = d.saves.values; sa = d.shotsAgainst.values; dates = pd.to_datetime(d.gameDate).values
    pre = P[(P.season == s) & (P.team == t)].set_index('gid')
    for c in (10, 20, 30, 40, 50):
        if Gt - c < 15: continue
        ids = set(seq[:c]) | set(pre.index)
        rest = seq[c:]; cur = seq[c - 1]; streak = 1
        while streak < c and seq[c - 1 - streak] == cur: streak += 1
        for g in ids:
            o = (seq[:c] == g); r = dict(season=s, team=t, gid=g, c=c, Gt=Gt, y=(rest == g).mean(), n_rest=len(rest),
                                         pre=pre.pre.get(g, 0.0) / pre.G.get(g, Gt) if g in pre.index else 0.0, n1=pre.n1.get(g, 0) if g in pre.index else 0,
                                         obs=o.mean(), l5=o[-5:].mean(), l10=o[-10:].mean(), l15=o[-15:].mean(), cur=int(cur == g), streak=streak if cur == g else -streak)
            svg = sv[:c][o].sum() / max(sa[:c][o].sum(), 1); svo = sv[:c][~o].sum() / max(sa[:c][~o].sum(), 1)
            r['sv'] = svg if o.sum() >= 3 else np.nan; r['sv_gap'] = (svg - svo) if (o.sum() >= 3 and (~o).sum() >= 3) else np.nan
            r['l5sv'] = sv[:c][o][-5:].sum() / max(sa[:c][o][-5:].sum(), 1) if o.sum() >= 3 else np.nan
            r['trend'] = r['l10'] - r['obs']
            rows.append(r)
D = pd.DataFrame(rows)
D['pre_rank'] = D.groupby(['season', 'team', 'c']).pre.rank(ascending=False, method='first')
D['obs_rank'] = D.groupby(['season', 'team', 'c']).obs.rank(ascending=False, method='first')
D['pre_top'] = D.groupby(['season', 'team', 'c']).pre.transform('max'); D['gap_pre'] = D.pre - D.pre_top
FE = ['pre', 'n1', 'obs', 'l5', 'l10', 'l15', 'cur', 'streak', 'sv', 'sv_gap', 'l5sv', 'trend', 'c', 'pre_rank', 'obs_rank', 'gap_pre']
def norm(d, col): return d[col].clip(0, 1) / d.groupby(['season', 'team', 'c'])[col].transform('sum').clip(lower=1e-6)
out = []
for s in range(2017, 2026):
    tr = D[D.season < s]; te = D[D.season == s].copy()
    k = min([2, 5, 10, 15, 20, 30, 40, 60], key=lambda k: np.average((((k * tr.pre + tr.c * tr.obs) / (k + tr.c)) - tr.y).abs(), weights=tr.n_rest))
    te['D0'] = (k * te.pre + te.c * te.obs) / (k + te.c); te['D0'] = norm(te, 'D0')
    te['Dobs'] = norm(te, 'obs')
    m = HGB(max_iter=300, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=40, random_state=0); m.fit(tr[FE], tr.y, sample_weight=tr.n_rest)
    te['D1'] = m.predict(te[FE]); te['D1'] = norm(te, 'D1'); te['k'] = k; out.append(te)
R = pd.concat(out, ignore_index=True); R.to_pickle('/home/claude/lab/goalie_detect.pkl')
err = lambda d, c: np.average((d[c] - d.y).abs() * d.n_rest, weights=None)
print('situations :', len(R), '· k appris :', sorted(R.k.unique()))
print('\nErreur moyenne en DÉPARTS RESTANTS par gardien :')
print(f'{"":12s}{"part observée":>15s}{"D0 mélange":>12s}{"D1 détection":>14s}')
for c, d in R.groupby('c'): print(f'{c:3d} matchs  ' + ''.join(f'{err(d, x):{w}.2f}' for x, w in (('Dobs', 15), ('D0', 12), ('D1', 14))))
print(f'{"tous":12s}' + ''.join(f'{err(R, x):{w}.2f}' for x, w in (('Dobs', 15), ('D0', 12), ('D1', 14))))
print('D1 bat D0 :', sum(err(d, 'D1') < err(d, 'D0') for _, d in R.groupby('season')), '/ 9 saisons')
rng = np.random.default_rng(0); seas = R.season.unique(); e = (R.D1 - R.y).abs() * R.n_rest - (R.D0 - R.y).abs() * R.n_rest
bs = [np.concatenate([e[R.season == s].values for s in rng.choice(seas, len(seas))]).mean() for _ in range(1000)]
print(f'D1 − D0 : {e.mean():+.2f} départs [{np.percentile(bs, 2.5):+.2f} ; {np.percentile(bs, 97.5):+.2f}]')
# le cas qui compte : gardiens qui n'étaient PAS le n° 1 prévu et qui prennent ≥ 60 % des départs restants
E = R[(R.pre_rank > 1)]
hit = E[E.y >= .6]
print(f'\nNouveaux n° 1 (pas le n° 1 d\'avant-saison, ≥ 60 % des départs restants) : {len(hit)} situations, {hit[["season","gid"]].drop_duplicates().shape[0]} gardiens-saisons')
for c, d in hit.groupby('c'):
    a = E[E.c == c]
    for x in ('D0', 'D1'):
        tp = (d[x] >= .5).sum(); fa = ((a[x] >= .5) & (a.y < .45)).sum()
        print(f'  {c:2d} matchs · {x} : repérés (prévu ≥ 50 %) {tp}/{len(d)} · fausses alertes {fa}', end='   ')
    print()
nm = gl.groupby('gid').goalieFullName.first()
print('\nExemples (à 20 matchs) :'); x = hit[hit.c == 20].assign(name=lambda d: d.gid.map(nm))
print(x[['season', 'team', 'name', 'pre', 'obs', 'l10', 'D0', 'D1', 'y']].round(2).to_string(index=False))
