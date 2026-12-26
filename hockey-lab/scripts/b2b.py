"""Deuxième match de deux soirs consécutifs (B2B) : les patineurs produisent-ils moins ? Les gardiens ?
Résidu = FP du match − moyenne du joueur sur la saison sans ce match. Saisons 2016-2025."""
import numpy as np, pandas as pd
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); sk = sk[sk.season.between(2016, 2025)].copy()
sk['d'] = pd.to_datetime(sk.gameDate)
tg = sk.groupby(['season', 'team', 'gameId']).d.first().reset_index().sort_values('d')
tg['rest'] = tg.groupby(['season', 'team']).d.diff().dt.days
pass
g = sk.groupby(['season', 'pid']).fp; s, n = g.transform('sum'), g.transform('size')
sk = sk[n >= 20]; sk['res'] = sk.fp - (s[n >= 20] - sk.fp) / (n[n >= 20] - 1)
sk['cat'] = np.select([sk.rest == 1, sk.rest == 2, sk.rest >= 3], ['B2B (2e soir)', '1 jour de repos', '2 jours ou +'], 'autre')
R = sk.groupby('cat').res.agg(['size', 'mean', 'sem']).round(3); print('Patineurs, écart aux FP habituels du joueur :\n', R)
by = sk[sk.rest == 1].groupby('season').res.mean().round(3); print('B2B par saison :', by.to_dict())
gl = pd.read_pickle('/home/claude/lab/gl.pkl'); gl = gl[gl.season.between(2016, 2025) & (gl.gamesStarted == 1)].copy()
gl['fp'] = 3 * gl.wins - gl.goalsAgainst + .2 * gl.saves + 3 * gl.shutouts + gl.otLosses
gl = gl.merge(tg[['season', 'team', 'gameId', 'rest']], on=['season', 'team', 'gameId'])
g2 = gl.groupby(['season', 'gid']).fp; s2, n2 = g2.transform('sum'), g2.transform('size')
gl = gl[n2 >= 15]; gl['res'] = gl.fp - (s2[n2 >= 15] - gl.fp) / (n2[n2 >= 15] - 1)
print('Gardiens partants, B2B contre autres :', gl.groupby(gl.rest == 1).res.agg(['size', 'mean', 'sem']).round(3).to_dict())
print('Adversaire au 2e soir (orest=1) :', sk.groupby(sk.orest == 1).res.agg(['size', 'mean', 'sem']).round(3).to_dict())
print('Par saison, adversaire B2B :', sk[sk.orest == 1].groupby('season').res.mean().round(3).to_dict())
