"""Cotes de fermeture (PuckAPI) et FP des gardiens, départ par départ. Validation chronologique : réglages appris sur les saisons antérieures seulement.
Base (sans cotes) : FP/départ du gardien à date (ramené vers la moyenne), force de l'équipe à date (buts pour, tirs pour/contre), domicile.
+ Cotes : probabilité de victoire sans marge et total de buts du match."""
import json, glob, numpy as np, pandas as pd
from sklearn.linear_model import Ridge, LogisticRegression
O = []
for f in glob.glob('/home/claude/lab/odds/*.json'):
    for g in json.load(open(f)):
        c = g.get('closing_line') or {}
        if c.get('home_ml') is None: continue
        O.append(dict(gameId=int(g['id']), home=g['homeTeam'], hml=c['home_ml'], aml=c['away_ml'], tot=c.get('total')))
O = pd.DataFrame(O); imp = lambda m: np.where(m < 0, -m / (-m + 100), 100 / (m + 100))
O['ph'] = imp(O.hml) / (imp(O.hml) + imp(O.aml))
g = pd.read_pickle('/home/claude/lab/gl.pkl'); g = g[(g.season >= 2020) & (g.gamesStarted == 1)].copy()
g['fp'] = 3 * g.wins - g.goalsAgainst + .2 * g.saves + 3 * g.shutouts + g.otLosses
g = g.merge(O, on='gameId', how='inner'); g['pw'] = np.where(g.team == g.home, g.ph, 1 - g.ph); g['H'] = (g.homeRoad == 'H').astype(int)
g['d'] = pd.to_datetime(g.gameDate); g = g.sort_values('d')
# résultats d'équipe à date (avant le match), sans regarder le match lui-même
tg = pd.read_pickle('/home/claude/lab/gl.pkl'); tg = tg[tg.season >= 2020].groupby(['gameId', 'team']).agg(ga=('goalsAgainst', 'sum'), sa=('shotsAgainst', 'sum'), opp=('opp', 'first'), d=('gameDate', 'first'), season=('season', 'first')).reset_index()
tg = tg.merge(tg[['gameId', 'team', 'ga', 'sa']].rename(columns={'team': 'opp', 'ga': 'gf', 'sa': 'sf'}), on=['gameId', 'opp']).sort_values('d')
for c in ['gf', 'sf', 'sa', 'ga']: tg['c_' + c] = tg.groupby(['season', 'team'])[c].transform(lambda x: x.shift().expanding().mean())
g = g.merge(tg[['gameId', 'team', 'c_gf', 'c_sf', 'c_sa']], on=['gameId', 'team']).merge(tg[['gameId', 'team', 'c_gf', 'c_sf', 'c_sa']].rename(columns={'team': 'opp', 'c_gf': 'o_gf', 'c_sf': 'o_sf', 'c_sa': 'o_sa'}), on=['gameId', 'opp'])
g['n'] = g.groupby(['season', 'gid']).cumcount(); g['cfp'] = g.groupby(['season', 'gid']).fp.transform(lambda x: x.shift().cumsum()).fillna(0)
g['cw'] = g.groupby(['season', 'gid']).wins.transform(lambda x: x.shift().cumsum()).fillna(0)
mu_fp, mu_w = g.fp.mean(), g.wins.mean(); k = 15
g['gfp'] = (g.cfp + k * mu_fp) / (g.n + k); g['gw'] = (g.cw + k * mu_w) / (g.n + k)
g = g[g.n >= 5].dropna(subset=['c_gf', 'o_gf']); g['tot'] = g.tot.fillna(g.tot.median())
B = ['gfp', 'gw', 'c_gf', 'c_sf', 'c_sa', 'o_gf', 'o_sf', 'o_sa', 'H']; M = B + ['pw', 'tot']
print('départs :', len(g), {s: (g.season == s).sum() for s in sorted(g.season.unique())})
res = []
for s in range(2021, 2027):
    tr, te = g[g.season < s], g[g.season == s]
    if not len(te): continue
    r = dict(season=s, n=len(te))
    for lab, X in [('base', B), ('cotes', M), ('cotes seules', ['pw', 'tot'])]:
        m = Ridge(alpha=1).fit(tr[X], tr.fp); r['fp_' + lab] = np.abs(m.predict(te[X]) - te.fp).mean()
        l = LogisticRegression(C=1, max_iter=2000).fit(tr[X], tr.wins); p = l.predict_proba(te[X])[:, 1]; r['br_' + lab] = ((p - te.wins) ** 2).mean()
    r['fp_moy'] = np.abs(tr.fp.mean() - te.fp).mean(); res.append(r)
R = pd.DataFrame(res); print(R.round(4).to_string(index=False))
print('\nmoyenne :', R.drop(columns=['season', 'n']).mean().round(4).to_dict())
print('écart-type des FP prévus (base vs cotes), 2025 :')
tr, te = g[g.season < 2025], g[g.season == 2025]
for lab, X in [('base', B), ('cotes', M)]: print('  ', lab, Ridge(alpha=1).fit(tr[X], tr.fp).predict(te[X]).std().round(3))
g.to_pickle('/home/claude/lab/goalie_odds.pkl')
