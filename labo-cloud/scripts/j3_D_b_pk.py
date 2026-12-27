# j3 (D_secondaires) (b) : test PROPRE de la regle fixee d'avance pour le DN adverse sur les PPP du soir, 2026-27 seulement.
# Regle (fixee le 25 dec., idee 04) : PPP x (xG accordes en DN par l'adversaire, rappel K = 59 vers a priori)^0,5, en plus des penalites^0,5 de l'app.
# Ajoutee PAR-DESSUS le gardien adverse (sv1500, idee 2) et les cotes ESPN (buts implicites), dont les coefficients sont appris sur 2020-2025.
# Periode vraiment neuve : 26 nov. -> 22 dec. 2026 (matchs 400-600), jamais vue quand la regle a ete fixee.
import sys, json, glob, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/scripts'); import lab_eval as LE
L = '/home/claude/lab/'; K4 = L + 'kodo_idees/04_pk_adverse/'; O = L + 'jan3/D_secondaires/'
rng = np.random.default_rng(44); CUT = 2026020399
out = []
def P(*a): s = ' '.join(map(str, a)); print(s, flush=True); out.append(s)
# ---------- 1. pk_games prolonge (xG accordes en DN par equipe-match) ----------
pg_old = pd.read_pickle(K4 + 'pk_games.pkl')
tg6 = pd.read_pickle(O + 'tg26x.pkl')
x = pd.read_pickle(L + 'xg_maison/xg_by_season/2026.pkl')[['game', 'per', 't', 'shooter', 'home', 'goal', 'en', 'xg']]
F2 = pd.read_pickle(L + 'xg_maison/shots_2026.pkl')[['game', 'per', 't', 'shooter', 'home', 'goal', 'en', 'sk_for', 'sk_ag']]
k = ['game', 'per', 't', 'shooter', 'home', 'goal', 'en']
M = F2.drop_duplicates(k).merge(x.drop_duplicates(k), on=k)
pp = M[(M.sk_for > M.sk_ag) & (M.sk_for <= 5) & (M.sk_ag >= 3)].assign(xgne=lambda z: z.xg * (1 - z.en))
A = pp.groupby(['game', 'home']).agg(xga=('xgne', 'sum'), ppga=('goal', 'sum')).reset_index(); A['home'] = 1 - A.home; A = A.rename(columns={'game': 'gameId'})
T = tg6[['season', 'gameId', 'date', 'team', 'opp', 'home', 'tpp', 'ppo']].merge(tg6[['gameId', 'team', 'tpp', 'ppo']].rename(columns={'team': 'opp', 'tpp': 'pk_toi', 'ppo': 'pen'}), on=['gameId', 'opp'])
T = T.merge(A, on=['gameId', 'home'], how='left').fillna({'xga': 0.0, 'ppga': 0.0})
new = T[T.gameId > CUT][['season', 'gameId', 'team', 'opp', 'pk_toi', 'pen', 'xga', 'ppga']]
chk = pg_old[pg_old.season == 2026].merge(T, on=['gameId', 'team'], suffixes=('', '_n'))
P(f'controle pk_games 2026 (<= 25 nov.) : corr xga {np.corrcoef(chk.xga, chk.xga_n)[0,1]:.4f}, pk_toi {np.corrcoef(chk.pk_toi, chk.pk_toi_n)[0,1]:.4f}')
g = pd.concat([pg_old[['season', 'gameId', 'team', 'opp', 'pk_toi', 'pen', 'xga', 'hd', 'ppga']], new], ignore_index=True)
g = g[g.season >= 2011].sort_values(['team', 'season', 'gameId']).reset_index(drop=True)
# ---------- 2. xga60_v2 (copie de ki_04_build2 pour xga seulement ; K et rho recalcules sur 2011-2025 -> doivent redonner 59) ----------
h = g[g.season < 2026].copy(); h['half'] = h.groupby(['team', 'season']).cumcount() % 2
agg = h.groupby(['season', 'team', 'half']).agg(A=('xga', 'sum'), B=('pk_toi', 'sum')).reset_index(); agg['r'] = agg.A / agg.B
w = agg.pivot_table(index=['season', 'team'], columns='half', values='r'); r = w.groupby(level=0).apply(lambda z: z[0].corr(z[1])).mean()
rel = 2 * r / (1 + r); KX = 82 * (1 - rel) / rel
full = h.groupby(['season', 'team']).agg(A=('xga', 'sum'), B=('pk_toi', 'sum')); full = (full.A / full.B).unstack('team')
RHO = np.nanmean([full.loc[s].corr(full.loc[s - 1]) for s in full.index[1:]])
P(f'K xG DN = {KX:.1f} matchs (attendu 59), rho = {RHO:.2f}')
lg = g.groupby('season')[['xga', 'pk_toi', 'pen']].sum(); lg['n'] = g.groupby('season').size()
tm = g.groupby(['season', 'team'])[['xga', 'pk_toi']].sum()
G = g.groupby(['team', 'season'])
for c in ['xga', 'pk_toi', 'pen']: g['c_' + c] = G[c].transform(lambda z: z.shift().cumsum()).fillna(0)
g['c_n'] = G.cumcount()
lgr = g.season.map((lg.xga / lg.pk_toi).shift(1)); prev = pd.Series((tm.xga / tm.pk_toi).values, index=tm.index)
prv = pd.Series(list(zip(g.season - 1, g.team))).map(prev).values; rel_prev = np.where(np.isnan(prv), 1.0, prv / lgr.values)
prior = lgr * (1 + RHO * (rel_prev - 1)); unit = g.season.map((lg.pk_toi / lg.n).shift(1))
g['xga60_v2'] = ((g.c_xga + KX * unit * prior) / (g.c_pk_toi + KX * unit)) / lgr
lgpen = g.groupby('season').pen.mean().shift(1); g['pen_app'] = (g.c_pen + 20 * g.season.map(lgpen)) / (g.c_n + 20) / g.season.map(lgpen)
v_old = pd.read_pickle(K4 + 'pk_feat_v2.pkl')[['gameId', 'team', 'xga60_v2']]
cc = v_old.merge(g[['gameId', 'team', 'xga60_v2']], on=['gameId', 'team'], suffixes=('', '_n')).dropna()
P(f'controle xga60_v2 vs fichier de l idee 04 (toutes saisons communes) : ecart max {np.abs(cc.xga60_v2 - cc.xga60_v2_n).max():.2e} sur {len(cc)} lignes')
g['xga_plac'] = g.groupby('season').xga60_v2.transform(lambda z: z.sample(frac=1, random_state=7).values)
# ---------- 3. lignes patineur-match ----------
hist = pd.read_pickle(K4 + 'eval_rows.pkl'); hist = hist[(hist.season >= 2020) & (hist.season <= 2025)]
hist = hist[['season', 'gameId', 'pid', 'opp', 'ppp', 'p_ppp', 'pfp', 'fp', 'an1', 'l_gk', 'l_ig', 'l_app', 'isD']]
sk = pd.read_pickle(L + 'sk.pkl'); sk = pd.concat([sk[(sk.season >= 2023) & (sk.season <= 2025)], pd.read_pickle(O + 'sk26x.pkl')], ignore_index=True)
sk['ppsh'] = sk.ppsh.clip(0, 1)
b = LE.base(sk); b = b[(b.season == 2026) & (b.n >= 5) & (b.p_ppp > 0)].copy(); del sk
b['an1'] = (b.c_pptoi / b.c_tpp.where(b.c_tpp > 0)).fillna(0) >= 0.5; b['isD'] = (b.grp == 'D').astype(float)
b = b.merge(g[['gameId', 'team', 'pen_app']].rename(columns={'team': 'opp'}), on=['gameId', 'opp'], how='left'); b['l_app'] = np.log(b.pen_app)
# gardien adverse (recette idea2.py, K = 1500 tirs) avec gl prolonge
gl = pd.read_pickle(L + 'gl.pkl'); gl = gl[gl.season <= 2026]
g26 = pd.read_pickle(O + 'gl26.pkl'); g26 = g26[g26.gameId > CUT]
gl = pd.concat([gl[gl.season < 2026], gl[(gl.season == 2026) & (gl.gameId <= CUT)], g26], ignore_index=True)
for c in ['saves', 'shotsAgainst', 'goalsAgainst', 'gamesStarted']: gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gl = gl.sort_values(['gid', 'date', 'gameId']); gb = gl.groupby(['season', 'gid'])
gl['c_sv'] = gb.saves.cumsum() - gl.saves; gl['c_sh'] = gb.shotsAgainst.cumsum() - gl.shotsAgainst
tot = gl.groupby(['gid', 'season'])[['saves', 'shotsAgainst']].sum().reset_index()
lgsv = gl.groupby('season').apply(lambda z: z.saves.sum() / z.shotsAgainst.sum()).to_dict()
hh = []
for lag, wt in ((1, 1), (2, .6), (3, .35)):
    z = tot[tot.season == 2026 - lag].copy(); z[['saves', 'shotsAgainst']] *= wt; hh.append(z)
hh = pd.concat(hh).groupby('gid')[['saves', 'shotsAgainst']].sum().rename(columns={'saves': 'h_sv', 'shotsAgainst': 'h_sh'}).reset_index()
g6 = gl[gl.season == 2026].merge(hh, on='gid', how='left').fillna({'h_sv': 0, 'h_sh': 0})
g6['sv1500'] = (g6.h_sv + g6.c_sv + 1500 * (lgsv[2026] - .006)) / (g6.h_sh + g6.c_sh + 1500)
st = g6[g6.gamesStarted == 1][['gameId', 'team', 'sv1500']].rename(columns={'team': 'opp'}).drop_duplicates(['gameId', 'opp'])
b = b.merge(st, on=['gameId', 'opp'], how='left'); ms = b.sv1500.mean(); b['l_gk'] = np.log(((1 - b.sv1500) / (1 - ms)).clip(.6, 1.5))
# cotes ESPN (pickcenter) ; meme formule que l'idee 04
E = pd.DataFrame(json.load(open(O + 'espn26.json'))).dropna(subset=['ou', 'mlh', 'mla'])
fix = {'TB': 'TBL', 'NJ': 'NJD', 'SJ': 'SJS', 'LA': 'LAK', 'UTAH': 'UTA', 'MON': 'MTL', 'WAS': 'WSH'}
E['home'] = E.home.replace(fix); E['away'] = E.away.replace(fix)
imp = lambda m: np.where(m < 0, -m / (-m + 100), 100 / (m + 100))
E['ph'] = imp(E.mlh.astype(float)) / (imp(E.mlh.astype(float)) + imp(E.mla.astype(float)))
th = tg6[tg6.home == 1][['gameId', 'date', 'team', 'opp']].rename(columns={'team': 'home', 'opp': 'away'}); th['date'] = th.date.astype(str).str[:10]
Eg = th.merge(E[['date', 'home', 'away', 'ph', 'ou']], on=['date', 'home', 'away'], how='left')
miss = Eg.ph.isna()
if miss.any():   # date ESPN decalee (match tardif) : on apparie a +/- 1 jour
    E2 = E.copy(); E2['d'] = pd.to_datetime(E2.date)
    for sh_ in (-1, 1):
        z = E2.assign(date=(E2.d + pd.Timedelta(days=sh_)).dt.strftime('%Y-%m-%d'))[['date', 'home', 'away', 'ph', 'ou']]
        f = th[miss.values].merge(z, on=['date', 'home', 'away'], how='inner')
        Eg = Eg.set_index('gameId'); Eg.loc[f.gameId, ['ph', 'ou']] = f[['ph', 'ou']].values; Eg = Eg.reset_index(); miss = Eg.ph.isna()
P(f'cotes ESPN appariees : {Eg.ph.notna().sum()} / {len(Eg)} matchs 2026-27')
od = [];
for gg in json.load(open(L + 'odds/20262027.json')):
    c = gg.get('closing_line') or {}
    if c.get('home_ml') is not None and c.get('total') is not None: od.append(dict(gameId=int(gg['id']), ph0=float(imp(c['home_ml']) / (imp(c['home_ml']) + imp(c['away_ml']))), tot0=c['total']))
cmp_ = Eg.merge(pd.DataFrame(od), on='gameId').dropna()
P(f'ESPN vs fichier de cotes du labo (meme match, n={len(cmp_)}) : corr prob. domicile {np.corrcoef(cmp_.ph, cmp_.ph0)[0,1]:.3f}, total identique {np.mean(cmp_.ou == cmp_.tot0):.2f}')
b = b.merge(Eg[['gameId', 'home', 'ph', 'ou']].rename(columns={'home': 'hteam'}), on='gameId', how='left')
pw = np.where(b.team == b.hteam, b.ph, 1 - b.ph); ig = b.ou * (0.5 + 0.55 * (pw - 0.5)); b['l_ig'] = np.log(ig / b.ou.mean() * 2)
b = b[['season', 'gameId', 'pid', 'opp', 'ppp', 'p_ppp', 'pfp', 'fp', 'an1', 'l_gk', 'l_ig', 'l_app', 'isD']]
d = pd.concat([hist, b], ignore_index=True)
d = d.merge(g[['gameId', 'team', 'xga60_v2', 'xga_plac']].rename(columns={'team': 'opp'}), on=['gameId', 'opp'], how='left')
d['Lx'] = np.log(d.xga60_v2); d['Lpl'] = np.log(d.xga_plac)
n0 = len(d); d = d.dropna(subset=['l_gk', 'l_ig', 'l_app', 'Lx', 'Lpl']).reset_index(drop=True)
P(f'lignes avec tout (gardien, cotes, DN) : {len(d)} / {n0} ; 2026-27 : {(d.season == 2026).sum()} dont periode neuve (> 25 nov.) {((d.season == 2026) & (d.gameId > CUT)).sum()}')
# ---------- 4. modeles ----------
def fitpois(X, y, off, it=40, lam=1.0):
    X = np.column_stack([np.ones(len(y)), X]); w = np.zeros(X.shape[1]); R = lam * np.eye(X.shape[1]); R[0, 0] = 0
    for _ in range(it):
        mu = np.exp(off + X @ w); st = np.linalg.solve((X * mu[:, None]).T @ X + R, X.T @ (y - mu) - R @ w); w += st
        if np.abs(st).max() < 1e-9: break
    return w
def pred(w, X, off): return np.exp(off + np.column_stack([np.ones(len(off)), X]) @ w)
def dev(y, mu): return 2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0) - (y - mu))
MODELS = {   # nom : (appris sur 2020-2025, decalages fixes)
    'A  app (penalites^0,5)': (['isD'], {'l_app': .5}),
    'A + DN^0,5 fixe': (['isD'], {'l_app': .5, 'Lx': .5}),
    'AGC  app + gardien + cotes': (['isD', 'l_gk', 'l_ig'], {'l_app': .5}),
    'AGC + DN^0,5 fixe': (['isD', 'l_gk', 'l_ig'], {'l_app': .5, 'Lx': .5}),
    'AGC + placebo^0,5': (['isD', 'l_gk', 'l_ig'], {'l_app': .5, 'Lpl': .5}),
}
tr = (d.season < 2026).values; te = (d.season == 2026).values; Pm = {}; W = {}
for m, (F, fx) in MODELS.items():
    off = np.log(d.p_ppp.values) + sum(e * d[c].values for c, e in fx.items())
    w = fitpois(d.loc[tr, F].values, d.ppp.values[tr], off[tr]); W[m] = w; Pm[m] = pred(w, d[F].values, off)
P('\ncoefficients appris sur 2020-2025 :')
for m in MODELS: P(f'  {m:28s} ' + ', '.join(f'{n}={v:+.3f}' for n, v in zip(['const'] + MODELS[m][0], W[m])))
y = d.ppp.values; fpr = lambda m: d.pfp.values + 2.9 * (Pm[m] - d.p_ppp.values)
def boot(diff, pid, B=1000):
    u, inv = np.unique(pid, return_inverse=True); S_ = np.bincount(inv, diff); N = np.bincount(inv)
    return np.percentile([S_[i].sum() / N[i].sum() for i in (rng.integers(0, len(u), len(u)) for _ in range(B))], [2.5, 97.5])
def table(mask, label, pairs):
    P(f'\n### {label} : {mask.sum()} matchs-joueurs')
    P('| comparaison | delta deviance PPP x1000 | IC 95 % | delta EQM FP x1000 | IC 95 % | delta EAM FP x1000 | 2 periodes gagnees |')
    P('|---|---|---|---|---|---|---|')
    per = np.where(d.gameId.values > CUT, 1, 0)
    for a, r_ in pairs:
        dd = dev(y, Pm[a]) - dev(y, Pm[r_]); ff = (d.fp.values - fpr(a)) ** 2 - (d.fp.values - fpr(r_)) ** 2; aa = np.abs(d.fp.values - fpr(a)) - np.abs(d.fp.values - fpr(r_))
        ci = boot(dd[mask], d.pid.values[mask]); cf = boot(ff[mask], d.pid.values[mask])
        wn = sum(dd[mask & (per == k_)].mean() < 0 for k_ in (0, 1) if (mask & (per == k_)).any())
        P(f'| {a} vs {r_} | {1000*dd[mask].mean():+.3f} | [{1000*ci[0]:+.3f} ; {1000*ci[1]:+.3f}] | {1000*ff[mask].mean():+.3f} | [{1000*cf[0]:+.3f} ; {1000*cf[1]:+.3f}] | {1000*aa[mask].mean():+.3f} | {wn}/2 |')
PAIRS = [('A + DN^0,5 fixe', 'A  app (penalites^0,5)'), ('AGC  app + gardien + cotes', 'A  app (penalites^0,5)'), ('AGC + DN^0,5 fixe', 'AGC  app + gardien + cotes'), ('AGC + placebo^0,5', 'AGC  app + gardien + cotes')]
an1 = d.an1.values.astype(bool); neuf = d.gameId.values > CUT
table(te, '2026-27 complete (au 22 dec.), tous', PAIRS)
table(te & an1, '2026-27 complete, AN1', PAIRS)
table(te & neuf, 'PERIODE NEUVE 26 nov. - 22 dec. (jamais vue), tous', PAIRS)
table(te & neuf & an1, 'PERIODE NEUVE, AN1', PAIRS)
# ---------- 5. ampleur en FP/soir ----------
a = d[te & an1]; pp_ = a.p_ppp.mean()
dfp = 2.9 * (Pm['AGC + DN^0,5 fixe'] - Pm['AGC  app + gardien + cotes'])[te & an1]
P(f'\nAmpleur (AN1 2026-27, p_ppp moyen {pp_:.3f}) : ajustement DN en FP/soir : moyenne |.| {np.abs(dfp).mean():.3f}, 10e centile {np.percentile(dfp,10):+.3f}, 90e {np.percentile(dfp,90):+.3f}, extremes {dfp.min():+.3f} / {dfp.max():+.3f}')
dfa = 2.9 * (Pm['AGC + DN^0,5 fixe'] - Pm['AGC  app + gardien + cotes'])[te]
P(f'Tous 2026-27 : moyenne |ajustement| {np.abs(dfa).mean():.3f} FP/soir')
for nm, c_, el in (('DN (fixe ^0,5)', 'Lx', .5), ('gardien adverse (appris)', 'l_gk', W['AGC + DN^0,5 fixe'][2]), ('cotes (apprises)', 'l_ig', W['AGC + DN^0,5 fixe'][3]), ('penalites (app ^0,5)', 'l_app', .5)):
    q = a[c_].quantile([.1, .9]).values; P(f'  {nm:26s} 10e->90e centile : {2.9*pp_*(np.exp(el*q[1])-np.exp(el*q[0])):+.3f} FP/soir (elasticite {el:+.2f})')
a = a.assign(pb=Pm['AGC  app + gardien + cotes'][te & an1], pdn=Pm['AGC + DN^0,5 fixe'][te & an1])
qq = a.groupby(pd.qcut(a.xga60_v2, 5, labels=['DN fort', 'q2', 'q3', 'q4', 'DN faible'])).agg(n=('ppp', 'size'), reel=('ppp', 'sum'), prevu_AGC=('pb', 'sum'), prevu_DN=('pdn', 'sum'))
qq['reel/AGC'] = qq.reel / qq.prevu_AGC; qq['reel/DN'] = qq.reel / qq.prevu_DN
P('\nAN1 2026-27, PPP reels / prevus par quintile du DN adverse :'); P(qq.round(3).to_markdown())
open(O + 'b_pk.md', 'w').write('\n'.join(out)); d[te].assign(**{k_: v[te] for k_, v in Pm.items()}).to_pickle(O + 'b_rows_2026.pkl')
