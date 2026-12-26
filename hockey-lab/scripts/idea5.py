import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd
gl = pd.read_pickle('/home/claude/lab/gl.pkl'); G = pd.read_pickle('/home/claude/lab/games.pkl'); tg = pd.read_pickle('/home/claude/lab/tg.pkl')
for c in ['saves', 'shotsAgainst', 'goalsAgainst', 'wins', 'otLosses', 'shutouts', 'gamesStarted']: gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gl['fp'] = 3 * gl['wins'] - gl['goalsAgainst'] + 0.2 * gl['saves'] + 3 * gl['shutouts'] + gl['otLosses']
gl = gl.sort_values(['gid', 'date', 'gameId']).copy()
st = gl['gamesStarted'] == 1
# FP par départ : historique (poids 1 ; 0,6 ; 0,35) + saison en cours, k = 80 (réglage de l'app)
S = gl[st].copy(); gb = S.groupby(['season', 'gid'])
S['c_fp'] = gb['fp'].cumsum() - S['fp']; S['n'] = gb.cumcount()
tot = S.groupby(['gid', 'season']).agg(fp=('fp', 'sum'), n=('fp', 'size')).reset_index()
lgfp = S.groupby('season')['fp'].mean()
H = []
for y in sorted(S['season'].unique()):
    p = []
    for lag, w in ((1, 1), (2, .6), (3, .35)):
        x = tot[tot['season'] == y - lag].copy(); x[['fp', 'n']] *= w; p.append(x)
    h = pd.concat(p).groupby('gid')[['fp', 'n']].sum().reset_index(); h['season'] = y; H.append(h)
S = S.merge(pd.concat(H).rename(columns={'fp': 'h_fp', 'n': 'h_n'}), on=['gid', 'season'], how='left').fillna({'h_fp': 0, 'h_n': 0})
lgs = S['season'].map(lgfp)
prior = (S['h_fp'] + 20 * (lgs - 0.3)) / (S['h_n'] + 20)
S['base'] = (80 * prior + S['c_fp']) / (80 + S['n'])
# contexte du match (équipe du gardien) depuis games.pkl (côté domicile et côté visiteur)
Gh = G.rename(columns={'team': 'tm', 'o_team': 'op'}).assign(pw_app=G['p_app'], pw_new=G['p_new'])
Ga = G.rename(columns={'o_team': 'tm', 'team': 'op'}).assign(pw_app=1 - G['p_app'], pw_new=1 - G['p_new'],
      c_gf=G['o_c_gf'], c_ga=G['o_c_ga'], c_n=G['o_c_n'], o_c_gf=G['c_gf'], o_c_ga=G['c_ga'], o_c_n=G['c_n'], svq=G['o_svq'], o_svq=G['svq'])
C = pd.concat([Gh, Ga])[['season', 'gameId', 'tm', 'pw_app', 'pw_new', 'c_gf', 'c_ga', 'c_n', 'o_c_gf', 'o_c_n', 'lg', 'svq']]
S = S.merge(C.rename(columns={'tm': 'team'}), on=['season', 'gameId', 'team'], how='inner')
# tirs : tirs accordés par son équipe et tirs de l'adversaire (cumul, ramenés)
T = tg[['season', 'gameId', 'team', 'c_sa', 'c_sf', 'c_n']].rename(columns={'c_n': 't_n'})
S = S.merge(T, on=['season', 'gameId', 'team'], how='left')
O = tg[['season', 'gameId', 'team', 'c_sf', 'c_n']].rename(columns={'team': 'opp', 'c_sf': 'o_sf', 'c_n': 'o_n'})
S = S.merge(O, on=['season', 'gameId', 'opp'], how='left')
lgS = S.groupby('season')['shotsAgainst'].transform('mean')
sa = (S['c_sa'] + 10 * lgS) / (S['t_n'] + 10); osf = (S['o_sf'] + 10 * lgS) / (S['o_n'] + 10)
S['eSA'] = sa * osf / lgS
S['eGA'] = S['eSA'] * (1 - S['svq'])
y = S['fp'].values
# app : base + 3 × (p − p contre une équipe moyenne) − 1,2 × GA × (attaque adverse − 1)
def sh(c, n, K, m): return (c + K * m) / (n + K)
pyth = lambda a, b: a ** 2.05 / (a ** 2.05 + b ** 2.05)
gf = sh(S['c_gf'], S['c_n'], 10, S['lg']); ga = sh(S['c_ga'], S['c_n'], 10, S['lg']); off = sh(S['o_c_gf'], S['o_c_n'], 10, S['lg']) / S['lg']
pbase = pyth(gf, ga)
gpg = (S['h_fp'] * 0 + 2.9)
S['p_app'] = np.maximum(0, S['base'] + 3 * (S['pw_app'] - pbase) - 1.2 * gpg * (off - 1))
S['p_app2'] = np.maximum(0, S['base'] + 3 * (S['pw_new'] - pbase) - 1.2 * gpg * (off - 1))
test = list(range(2016, 2026)); m = S['season'].isin(test) & (S['n'] >= 3)
def mse(col): return S[m].assign(e=(S['fp'] - S[col]) ** 2).groupby('season')['e'].mean()
# modèle structurel : régression hors échantillon sur [base, p victoire, tirs attendus, buts attendus]
Xs = np.c_[np.ones(len(S)), S['base'], S['pw_new'], S['eSA'], S['eGA']]
S['p_str'] = np.nan
for s in test:
    tr = (S['season'] != s) & S['season'].isin(test) & (S['n'] >= 3); te = S['season'] == s
    w = np.linalg.lstsq(Xs[tr.values], y[tr.values], rcond=None)[0]; S.loc[te, 'p_str'] = Xs[te.values] @ w
w_all = np.linalg.lstsq(Xs[m.values], y[m.values], rcond=None)[0]
b0, b1, b2, b3 = mse('base'), mse('p_app'), mse('p_app2'), mse('p_str')
print('départs évalués', int(m.sum()), '· FP moyen par départ', round(S.loc[m, 'fp'].mean(), 2), '· variance', round(S.loc[m, 'fp'].var(), 2))
print('EQM moyenne : base seule', round(b0.mean(), 3), '· app actuelle', round(b1.mean(), 3), '· app avec nouveau % victoire', round(b2.mean(), 3), '· modèle par le match', round(b3.mean(), 3))
print('saisons gagnées vs app actuelle : nouveau % victoire', int((b2 < b1).sum()), '/10 · modèle par le match', int((b3 < b1).sum()), '/10')
print('gain par saison (modèle par le match vs app) :', ' '.join(f'{s%100:02d}:{v:+.3f}' for s, v in (b1 - b3).items()))
print('coefficients (base, p victoire, tirs attendus, buts attendus) :', np.round(w_all, 3))
for name, cols in [('sans la base (p, tirs, buts attendus)', ['pw_new', 'eSA', 'eGA']), ('avec % victoire de l\'app', ['base', 'pw_app', 'eSA', 'eGA'])]:
    X2 = np.c_[np.ones(len(S)), S[cols].values]; col = 'q_' + name[:4]; S[col] = np.nan
    for s in test:
        tr = (S['season'] != s) & S['season'].isin(test) & (S['n'] >= 3); te = S['season'] == s
        w = np.linalg.lstsq(X2[tr.values], y[tr.values], rcond=None)[0]; S.loc[te, col] = X2[te.values] @ w
    bb = mse(col); print(f'{name}: EQM {bb.mean():.3f} · saisons gagnées vs app {int((bb < b1).sum())}/10 · coefficients', np.round(np.linalg.lstsq(X2[m.values], y[m.values], rcond=None)[0], 3))
print('écart-type de eSA', round(S['eSA'].std(), 2), 'eGA', round(S['eGA'].std(), 3), '· moyenne eSA', round(S['eSA'].mean(), 1), 'eGA', round(S['eGA'].mean(), 2))
# niveau de la ligue connu avant le match : FP moyen par départ de la saison passée, et de cette saison jusqu'ici (cumul de la ligue)
lgm = S.groupby('season')['fp'].mean(); S['lg_prev'] = S['season'].map(lambda s: lgm.get(s - 1, np.nan))
S = S.sort_values(['date', 'gameId']); cs = S.groupby('season')['fp'].cumsum() - S['fp']; cn = S.groupby('season').cumcount()
S['lg_cur'] = ((cs + 300 * S['lg_prev']) / (cn + 300))   # ramené vers la saison passée (300 départs)
S = S.sort_index(); y = S['fp'].values; m = S['season'].isin(test) & (S['n'] >= 3) & S['lg_prev'].notna()
for name, cols in [('p, tirs, buts attendus', ['pw_new', 'eSA', 'eGA']), ('+ niveau de la ligue (saison passée)', ['pw_new', 'eSA', 'eGA', 'lg_prev']),
                   ('+ niveau de la ligue (saison en cours ramenée)', ['pw_new', 'eSA', 'eGA', 'lg_cur'])]:
    X2 = np.c_[np.ones(len(S)), S[cols].values]; col = 'z_' + str(len(cols)) + name[:3]; S[col] = np.nan
    for s in test:
        tr = (S['season'] != s) & m; te = (S['season'] == s) & m
        w = np.linalg.lstsq(X2[tr.values], y[tr.values], rcond=None)[0]; S.loc[te, col] = X2[te.values] @ w
    e = S[m].assign(e=(S['fp'] - S[col]) ** 2, b=S['fp'] - S[col]).groupby('season')[['e', 'b']].mean()
    print(f'{name}: EQM {e["e"].mean():.3f} · biais moyen par saison', e['b'].round(2).to_dict(), '· coef', np.round(np.linalg.lstsq(X2[m.values], y[m.values], rcond=None)[0], 3))
