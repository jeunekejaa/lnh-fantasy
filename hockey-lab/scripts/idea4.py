import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd
tg = pd.read_pickle('/home/claude/lab/tg.pkl'); gl = pd.read_pickle('/home/claude/lab/gl.pkl')
tg['win'] = pd.to_numeric(tg['wins'], errors='coerce').fillna(0)
# force de la saison passée (buts pour/contre par match)
ly = tg.groupby(['season', 'team'])[['gf', 'ga']].mean().reset_index(); ly['season'] += 1
ly = ly.rename(columns={'gf': 'ly_gf', 'ga': 'ly_ga'})
tg = tg.merge(ly, on=['season', 'team'], how='left')
# gardien partant : % d'arrêts ramené (comme l'idée 2)
st = pd.read_pickle('/home/claude/lab/idea2.pkl')   # par patineur ; on reconstruit par équipe-match ci-dessous
gl = gl.sort_values(['gid', 'date', 'gameId']).copy()
for c in ['saves', 'shotsAgainst']: gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gb = gl.groupby(['season', 'gid']); gl['c_sv'] = gb['saves'].cumsum() - gl['saves']; gl['c_sh'] = gb['shotsAgainst'].cumsum() - gl['shotsAgainst']
tot = gl.groupby(['gid', 'season'])[['saves', 'shotsAgainst']].sum().reset_index()
lgsv = gl.groupby('season').apply(lambda x: x['saves'].sum() / x['shotsAgainst'].sum())
H = []
for y in sorted(gl['season'].unique()):
    p = []
    for lag, w in ((1, 1), (2, .6), (3, .35)):
        x = tot[tot['season'] == y - lag].copy(); x[['saves', 'shotsAgainst']] *= w; p.append(x)
    h = pd.concat(p).groupby('gid')[['saves', 'shotsAgainst']].sum().reset_index(); h['season'] = y; H.append(h)
gl = gl.merge(pd.concat(H).rename(columns={'saves': 'h_sv', 'shotsAgainst': 'h_sh'}), on=['gid', 'season'], how='left').fillna({'h_sv': 0, 'h_sh': 0})
gl['svq'] = (gl['h_sv'] + gl['c_sv'] + 3000 * (gl['season'].map(lgsv) - 0.006)) / (gl['h_sh'] + gl['c_sh'] + 3000)
S = gl[gl['gamesStarted'] == 1][['season', 'gameId', 'team', 'svq']]
tg = tg.merge(S, on=['season', 'gameId', 'team'], how='left')
tg['svq'] = tg['svq'].fillna(tg['season'].map(lgsv) - 0.006)
lg = tg.groupby('season')['gf'].transform('mean')
H_ = tg[tg['home'] == 1].copy()
A_ = tg[tg['home'] == 0][['season', 'gameId', 'c_gf', 'c_ga', 'c_n', 'ly_gf', 'ly_ga', 'svq', 'b2b', 'team']].add_prefix('o_').rename(columns={'o_season': 'season', 'o_gameId': 'gameId'})
g = H_.merge(A_, on=['season', 'gameId'])
g['lg'] = g['season'].map(tg.groupby('season')['gf'].mean())
def sh(c, n, K, m): return (c + K * m) / (n + K)
def pyth(a, b, e=2.05): return a ** e / (a ** e + b ** e)
K = 10
hgf = sh(g['c_gf'], g['c_n'], K, g['lg']); hga = sh(g['c_ga'], g['c_n'], K, g['lg'])
agf = sh(g['o_c_gf'], g['o_c_n'], K, g['lg']); aga = sh(g['o_c_ga'], g['o_c_n'], K, g['lg'])
ea = hgf * aga / g['lg']; eb = agf * hga / g['lg']
g['p_app'] = np.clip(pyth(ea, eb) + 0.02, 0.15, 0.85)
y = g['win'].values
def ll(p, m): p = np.clip(p[m], 1e-4, 1 - 1e-4); return -np.mean(y[m] * np.log(p) + (1 - y[m]) * np.log(1 - p))
def br(p, m): return np.mean((p[m] - y[m]) ** 2)
# variables pour une régression logistique (ajustée hors échantillon, saison par saison)
def lgt(p): p = np.clip(p, 1e-4, 1 - 1e-4); return np.log(p / (1 - p))
# force « mélangée » : saison passée ramenée vers la moyenne, puis saison en cours avec K matchs
def mix(c, n, lyv, K2):
    pri = 0.5 * lyv.fillna(g['lg']) + 0.5 * g['lg']
    return (c + K2 * pri) / (n + K2)
X = {}
X['app'] = np.c_[lgt(g['p_app'])]
for K2 in (20, 40):
    hgf2, hga2 = mix(g['c_gf'], g['c_n'], g['ly_gf'], K2), mix(g['c_ga'], g['c_n'], g['ly_ga'], K2)
    agf2, aga2 = mix(g['o_c_gf'], g['o_c_n'], g['o_ly_gf'], K2), mix(g['o_c_ga'], g['o_c_n'], g['o_ly_ga'], K2)
    base = lgt(pyth(hgf2 * aga2 / g['lg'], agf2 * hga2 / g['lg']))
    X[f'saison passée K={K2}'] = np.c_[base]
    X[f'saison passée K={K2} + gardiens'] = np.c_[base, (g['svq'] - g['o_svq']) * 100]
    X[f'saison passée K={K2} + gardiens + 2e soir'] = np.c_[base, (g['svq'] - g['o_svq']) * 100, g['b2b'].fillna(0) - g['o_b2b'].fillna(0)]
seasons = sorted(g['season'].unique()); test = [s for s in seasons if s >= 2016]
def fit(Xm, yv):
    Xb = np.c_[np.ones(len(Xm)), Xm]; w = np.zeros(Xb.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-Xb @ w)); Hh = Xb.T @ (Xb * (p * (1 - p))[:, None]) + 1e-6 * np.eye(len(w)); w -= np.linalg.solve(Hh, Xb.T @ (p - yv))
    return w
print('matchs', len(g), '· victoire à domicile', round(y.mean(), 3))
res = {}
for name, Xm in X.items():
    out = {}
    for s in test:
        tr = (g['season'] != s).values & (g['season'] >= 2016).values; te = (g['season'] == s).values
        w = fit(Xm[tr], y[tr]); p = 1 / (1 + np.exp(-np.c_[np.ones(te.sum()), Xm[te]] @ w))
        P = np.full(len(y), np.nan); P[te] = p; out[s] = (ll(P, te), br(P, te))
    res[name] = out
ref = {s: (ll(g['p_app'].values, (g['season'] == s).values), br(g['p_app'].values, (g['season'] == s).values)) for s in test}
print(f"{'modèle':45s} logloss moyen  Brier moyen  saisons gagnées vs l'app (logloss)")
print(f"{'app actuelle (telle quelle)':45s} {np.mean([v[0] for v in ref.values()]):.4f}       {np.mean([v[1] for v in ref.values()]):.4f}")
for name, out in res.items():
    wins = sum(out[s][0] < ref[s][0] for s in test)
    print(f"{name:45s} {np.mean([v[0] for v in out.values()]):.4f}       {np.mean([v[1] for v in out.values()]):.4f}       {wins}/{len(test)}")
print('pile ou face : logloss', round(np.log(2), 4), '· toujours le taux à domicile :', round(ll(np.full(len(y), y.mean()), g['season'].isin(test).values), 4))
w = fit(X['saison passée K=40 + gardiens + 2e soir'][g['season'].isin(test).values], y[g['season'].isin(test).values]); print('coefficients (tout) :', np.round(w, 3))
g[['season', 'gameId', 'team', 'o_team', 'win', 'p_app', 'svq', 'o_svq']].to_pickle('/home/claude/lab/games.pkl')
# prédiction hors échantillon du meilleur modèle, gardée pour les gardiens
Xm = X['saison passée K=40 + gardiens + 2e soir']; g['p_new'] = np.nan
for s in test:
    tr = (g['season'] != s).values & (g['season'] >= 2016).values; te = (g['season'] == s).values
    w = fit(Xm[tr], y[tr]); g.loc[te, 'p_new'] = 1 / (1 + np.exp(-np.c_[np.ones(te.sum()), Xm[te]] @ w))
m = g['season'].isin(test)
acc = lambda p: ((g.loc[m, p] > 0.5) == (g.loc[m, 'win'] == 1)).mean()
print('bons pronostics (favori gagne) : app', round(acc('p_app'), 3), '· nouveau', round(acc('p_new'), 3))
for lo, hi in [(0, .35), (.35, .45), (.45, .55), (.55, .65), (.65, 1)]:
    s = m & (g['p_new'] >= lo) & (g['p_new'] < hi); print(f'  prévu {lo:.2f}-{hi:.2f} : n={int(s.sum())} prévu {g.loc[s, "p_new"].mean():.3f} réel {g.loc[s, "win"].mean():.3f}')
g[['season', 'gameId', 'team', 'o_team', 'win', 'p_app', 'p_new', 'svq', 'o_svq', 'c_gf', 'c_ga', 'c_n', 'o_c_gf', 'o_c_ga', 'o_c_n', 'lg']].to_pickle('/home/claude/lab/games.pkl')
