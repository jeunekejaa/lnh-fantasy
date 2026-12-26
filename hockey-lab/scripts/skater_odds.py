"""Les cotes améliorent-elles les patineurs ?
Test 1 (match par match) : FP d'un match ~ niveau du joueur à date + adversaire à date (comme l'app) [+ cotes : prob. de victoire, total].
Test 2 (reste de saison) : erreur de Xavier (XC) à 20 et 30 matchs ~ force offensive de l'équipe selon le marché vs buts réels à date.
Validation chronologique : appris sur les saisons antérieures seulement."""
import json, glob, numpy as np, pandas as pd
from sklearn.linear_model import Ridge
O = []
for f in glob.glob('/home/claude/lab/odds/*.json'):
    for g in json.load(open(f)):
        c = g.get('closing_line') or {}
        if c.get('home_ml') is None or c.get('total') is None: continue
        O.append(dict(gameId=int(g['id']), hteam=g['homeTeam'], hml=c['home_ml'], aml=c['away_ml'], tot=c['total']))
O = pd.DataFrame(O); imp = lambda m: np.where(m < 0, -m / (-m + 100), 100 / (m + 100)); O['ph'] = imp(O.hml) / (imp(O.hml) + imp(O.aml))
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); sk = sk[sk.season >= 2020].merge(O, on='gameId')
sk['pw'] = np.where(sk.team == sk.hteam, sk.ph, 1 - sk.ph)
sk['ig'] = sk.tot / 2 + (sk.pw - .5) * 2.2      # buts implicites de l'équipe (approximation)
sk = sk.sort_values(['pid', 'season', 'gameDate'])
G = sk.groupby(['pid', 'season']).fp; sk['n'] = G.cumcount(); sk['cfp'] = G.transform(lambda x: x.shift().cumsum()).fillna(0)
mu = sk.groupby('grp').fp.transform('mean'); sk['lvl'] = (sk.cfp + 20 * mu) / (sk.n + 20)
# adversaire à date : buts accordés par match (sans regarder le match)
tg = sk.groupby(['gameId', 'team', 'opp', 'season', 'gameDate']).g.sum().reset_index().rename(columns={'g': 'gf'}).sort_values('gameDate')
tg['c_gf'] = tg.groupby(['season', 'team']).gf.transform(lambda x: x.shift().expanding().mean())
tg = tg.merge(tg[['gameId', 'team', 'gf']].rename(columns={'team': 'opp', 'gf': 'ga'}), on=['gameId', 'opp'])
tg['c_ga'] = tg.groupby(['season', 'team']).ga.transform(lambda x: x.shift().expanding().mean())
sk = sk.merge(tg[['gameId', 'team', 'c_gf']], on=['gameId', 'team']).merge(tg[['gameId', 'team', 'c_ga']].rename(columns={'team': 'opp', 'c_ga': 'o_ga'}), on=['gameId', 'opp'])
sk = sk[sk.n >= 10].dropna(subset=['c_gf', 'o_ga'])
for c in ['c_gf', 'o_ga', 'ig', 'tot', 'pw']: sk['x_' + c] = sk.lvl * sk[c]        # effet proportionnel au niveau du joueur
B = ['lvl', 'x_c_gf', 'x_o_ga', 'home']; M = B + ['x_ig', 'x_tot', 'x_pw']
print('Test 1 — matchs de patineurs :', len(sk))
for grp in ['F', 'D']:
    rows = []
    for s in range(2021, 2027):
        tr, te = sk[(sk.season < s) & (sk.grp == grp)], sk[(sk.season == s) & (sk.grp == grp)]
        mb = Ridge(alpha=1).fit(tr[B], tr.fp); mm = Ridge(alpha=1).fit(tr[M], tr.fp)
        pb, pm = mb.predict(te[B]), mm.predict(te[M])
        # semaine : somme des matchs du joueur dans une semaine
        te = te.assign(pb=pb, pm=pm, wk=pd.to_datetime(te.gameDate).dt.to_period('W'))
        W = te.groupby(['pid', 'wk'])[['fp', 'pb', 'pm']].sum()
        rows.append((s, np.abs(pb - te.fp).mean(), np.abs(pm - te.fp).mean(), np.abs(W.pb - W.fp).mean(), np.abs(W.pm - W.fp).mean()))
    R = pd.DataFrame(rows, columns=['saison', 'match sans', 'match avec', 'semaine sans', 'semaine avec'])
    print(grp, '\n', R.round(4).to_string(index=False), '\n moyenne', R.mean().round(4).to_dict(), ' saisons gagnées (semaine) :', (R['semaine avec'] < R['semaine sans']).sum(), '/', len(R))
# Test 2 : force de l'équipe selon le marché, à date, contre l'erreur de Xavier sur le reste de saison
X = pd.read_pickle('/home/claude/lab/profx_xg_app.pkl'); X = X[X.season >= 2020]
skn = sk[['pid', 'season', 'n', 'team']].copy()
tm = sk.groupby(['season', 'team', 'gameDate']).agg(ig=('ig', 'first'), gf=('c_gf', 'first')).reset_index().sort_values('gameDate')
tm['mig'] = tm.groupby(['season', 'team']).ig.transform(lambda x: x.expanding().mean())
last = sk.sort_values('gameDate').groupby(['pid', 'season', 'n']).agg(team=('team', 'first'), d=('gameDate', 'first')).reset_index()
X = X.merge(last.rename(columns={'n': 'nn'}).assign(n=lambda d: d.nn + 1), on=['pid', 'season', 'n']).merge(tm.rename(columns={'gameDate': 'd'}), on=['season', 'team', 'd'])
X['gap'] = X.mig - X.gf; X['res'] = X.r_fp - X.XC; X['xgap'] = X.gap * X.XC
print('\nTest 2 — erreur de Xavier sur le reste de la saison, n =', len(X))
for n in [20, 30]:
    out = []
    for s in range(2021, 2026):
        tr, te = X[(X.season < s) & (X.n == n)], X[(X.season == s) & (X.n == n)]
        if not len(tr) or not len(te): continue
        m = Ridge(alpha=1, fit_intercept=False).fit(tr[['xgap']], tr.res, sample_weight=tr.m)
        out.append((s, (np.abs(te.res) * te.m).sum() / te.m.sum(), (np.abs(te.res - m.predict(te[['xgap']])) * te.m).sum() / te.m.sum(), m.coef_[0]))
    R = pd.DataFrame(out, columns=['saison', 'Xavier', 'Xavier + marché', 'coef']); print(f'à {n} matchs\n', R.round(4).to_string(index=False))
