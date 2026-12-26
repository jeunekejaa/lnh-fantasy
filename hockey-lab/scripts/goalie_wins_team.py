"""Victoires des gardiens : la force de l'équipe devant lui prévoit-elle mieux ses victoires futures que son propre taux de victoires ?
Point de coupe : 15 départs. Cible : victoires par départ sur le reste de la saison (au moins 10 départs restants).
Réglages appris uniquement sur les saisons antérieures ; saisons jugées 2016-17 à 2025-26 (sauf 2019-20, 2020-21 pour l'entraînement seulement si présentes)."""
import numpy as np, pandas as pd
from sklearn.linear_model import Ridge
g = pd.read_pickle('/home/claude/lab/gl.pkl'); g = g[g.season.between(2012, 2025)]
g['d'] = pd.to_datetime(g.gameDate)
# résultats d'équipe par match (buts pour = buts contre de l'adversaire)
tm = g.groupby(['gameId', 'team']).agg(ga=('goalsAgainst', 'sum'), sa=('shotsAgainst', 'sum'), d=('d', 'first'), season=('season', 'first'), opp=('opp', 'first')).reset_index()
tm = tm.merge(tm[['gameId', 'team', 'ga', 'sa']].rename(columns={'team': 'opp', 'ga': 'gf', 'sa': 'sf'}), on=['gameId', 'opp'])
rows = []
for (s, gid), G in g[g.gamesStarted == 1].sort_values('d').groupby(['season', 'gid']):
    if len(G) < 25: continue
    c = G.iloc[14]['d']; pre, post = G.iloc[:15], G.iloc[15:]
    tms = pre.team.mode()[0]; T = tm[(tm.season == s) & (tm.team == tms) & (tm.d <= c)]
    L = tm[(tm.season == s) & (tm.d <= c)]
    rows.append(dict(season=s, gid=gid, m=len(post), y=post.wins.mean(), w=pre.wins.mean(),
                     sv=pre.saves.sum() / pre.shotsAgainst.sum(), gf=T.gf.mean() - L.gf.mean(), sf=T.sf.mean() - L.sf.mean(), sa=T.sa.mean() - L.sa.mean(),
                     tw=(T.gf > T.ga).mean()))
R = pd.DataFrame(rows); R['sv'] -= R.groupby('season').sv.transform('mean')
F = {'A : son taux de victoires': ['w'], 'B : force de l\'équipe (buts pour, tirs pour/contre)': ['gf', 'sf', 'sa'],
     'C : A + B': ['w', 'gf', 'sf', 'sa'], 'D : C + son % d\'arrêts': ['w', 'gf', 'sf', 'sa', 'sv']}
out = {k: [] for k in F}; out['moyenne de la ligue'] = []
for s in sorted(R.season.unique()):
    if s < 2016: continue
    tr, te = R[R.season < s], R[R.season == s]
    out['moyenne de la ligue'].append(np.abs(tr.y.mean() - te.y) @ te.m / te.m.sum())
    for k, cols in F.items():
        m = Ridge(alpha=1.0).fit(tr[cols], tr.y, sample_weight=tr.m); out[k].append(np.abs(m.predict(te[cols]) - te.y) @ te.m / te.m.sum())
print('n gardiens-saisons jugés :', (R.season >= 2016).sum())
for k, v in out.items(): print(f'  {k:52s} erreur {np.mean(v):.4f} victoire/départ   saisons gagnées contre A : {sum(a < b for a, b in zip(v, out["A : son taux de victoires"]))}/{len(v)}')
m = Ridge(alpha=1.0).fit(R[F['D : C + son % d\'arrêts']], R.y, sample_weight=R.m); print('coefficients D :', dict(zip(F['D : C + son % d\'arrêts'], m.coef_.round(3))))
