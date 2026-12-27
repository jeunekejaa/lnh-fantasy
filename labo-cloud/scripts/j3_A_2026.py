# j3 (A_strange_prod) 3-5 : Doctor Strange version production applique a 2026-27 (jamais vue).
# (a) reconstruit toutes les variables a partir des matchs (fonction feats), controlee sur 2025-26 contre la table d'entrainement ;
# (b) verification a n = 10 et 20 : prediction des matchs suivants deja joues (jusqu'au 22 dec.) ; Strange vs Xavier vs formule app (+ d-1.1, melange 75/25) ;
# (c) projections courantes de chaque patineur + decomposition de l'ecart Strange - Xavier -> projections_2026-27.csv
import numpy as np, pandas as pd, pickle, glob, json, sys, unicodedata
sys.path.insert(0, '/home/claude/scripts'); from famtest import mk
L = '/home/claude/lab/'; OUTD = L + 'jan3/A_strange_prod/'
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC); KAPP = dict(g=20, a=50, ppp=50, shp=50, sog=5, hit=12, blk=50)
HLS = (0, 60, 40, 30, 20, 15, 10); ROLE = ('g', 'a', 'sog', 'hit', 'blk')
chs = pickle.load(open(OUTD + 'x0_prod.pkl', 'rb')); FIN = pickle.load(open(OUTD + 'ridge_prod.pkl', 'rb'))
APP = dict(K={c: 1 for c in ST}, KD={c: 1 for c in ST}, H={c: 0 for c in ST}, r=0.5, rh=0)
pg3 = pd.read_pickle(L + 'xg_v3/player_games.pkl')[['pid', 'gameId', 'ixg', 'ongf', 'onxgf', 'igoals', 'a1', 'a2']]
P0 = pd.read_pickle(L + 'kodo12/P.pkl')
# carriere (ipp_car, ppg_car) : comme xgv3_strange.build, saisons < y
Wc = pg3.merge(P0[['pid', 'gameId', 'season']], on=['pid', 'gameId']).groupby(['pid', 'season']).agg(g=('igoals', 'sum'), a1=('a1', 'sum'), a2=('a2', 'sum'), ongf=('ongf', 'sum'), gp=('gameId', 'size')).reset_index()
def career(y):
    w = Wc[Wc.season < y].groupby('pid')[['g', 'a1', 'a2', 'ongf', 'gp']].sum()
    return pd.DataFrame({'pid': w.index.values, 'ipp_car': ((w.g + w.a1 + w.a2) / w.ongf.where(w.ongf >= 20)).values, 'ppg_car': ((w.g + w.a1 + w.a2) / w.gp).where(w.gp >= 40).values})
def base(y):
    V = pd.read_pickle(L + f'honest_v71ps_parts/{y}.pkl'); t = sum(SC[c] * V['ps_' + c] for c in ST)
    for c in ST: V['b_' + c] = V['ps_' + c] * V.v7c / t
    return V[['pid'] + ['b_' + c for c in ST]]
def ewm_grp(x, newg, lam):
    S = np.zeros(len(x)); N = np.zeros(len(x)); s = n = 0.0
    for i in range(len(x)):
        if newg[i]: s = n = 0.0
        s = lam * s + x[i]; n = lam * n + 1; S[i] = s; N[i] = n
    return S, N
def feats(T, y, toi_ly, cuts=(5, 10, 20, 30, 50), last=False):
    T = T.sort_values(['pid', 'gameDate', 'gameId']).reset_index(drop=True); g = T.groupby('pid'); T['k'] = g.cumcount() + 1
    T['pts'] = T.g + T.a
    T['t10'] = g.toi.transform(lambda x: x.rolling(10, min_periods=5).sum()); T['p10'] = g.pts.transform(lambda x: x.rolling(10, min_periods=5).sum())
    T['toi10'] = T.t10 / 10; T['pts60'] = T.p10 / T.t10 * 60
    gg = T.groupby(['gameId', 'team', 'grp'])
    T['rk_p'] = gg.pts60.rank(ascending=False); T['rk_t'] = gg.toi10.rank(ascending=False); T['merit_pts'] = T.rk_t - T.rk_p
    T['rk'] = gg.toi.rank(ascending=False); g = T.groupby('pid')
    T['rk5'] = g.rk.transform(lambda x: x.rolling(5, min_periods=3).mean()); T['rk_prev5'] = T.groupby('pid').rk5.shift(5)
    T['rk_all'] = g.rk.transform(lambda x: x.expanding().mean()); T['d_rk5'] = T.rk_prev5 - T.rk5
    T['promo'] = (T.d_rk5 >= 2).astype(float); T['demo'] = (T.d_rk5 <= -2).astype(float); T['rk_vs_all'] = T.rk_all - T.rk5
    T = T.merge(pg3[['pid', 'gameId', 'ixg', 'ongf', 'onxgf']], on=['pid', 'gameId'], how='left'); T = T.sort_values(['pid', 'k']).reset_index(drop=True)
    g = T.groupby('pid')
    for c in ['g', 'a', 'ixg', 'ongf', 'onxgf']: T['c_' + c] = g[c].transform(lambda x: x.fillna(0).cumsum())
    for c in ST + ['toi', 'fp']: T['o_' + c] = g[c].cumsum()
    newg = np.r_[True, T.pid.values[1:] != T.pid.values[:-1]]
    for hl in HLS[1:]:
        lam = 0.5 ** (1 / hl)
        for c in ST + ['toi']:
            S, N = ewm_grp(T[c].values.astype(float), newg, lam); T[f'S{hl}_{c}'] = S
        T[f'N{hl}'] = N
    # cible : FP/match sur les matchs suivants deja joues
    T['N_tot'] = g.k.transform('max'); T['cumfp'] = g.fp.cumsum(); T['totfp'] = g.fp.transform('sum')
    T['m'] = T.N_tot - T.k; T['y'] = (T.totfp - T.cumfp) / T.m.replace(0, np.nan)
    T['next_date'] = g.gameDate.shift(-1)
    C = T[T.k == T.N_tot].copy() if last else T[T.k.isin(cuts)].copy()
    C['n'] = C.k; C['season'] = y; C['F'] = (C.grp != 'D').astype(int); C['o_fp'] = sum(SC[c] * C['o_' + c] for c in ST) / C.n
    C['fin'] = (C.c_g - C.c_ixg) / C.n; C['onl'] = (C.c_ongf - C.c_onxgf) / C.n; C['ipp'] = (C.c_g + C.c_a) / C.c_ongf.replace(0, np.nan)
    C = C.merge(career(y), on='pid', how='left'); C['d_ipp'] = C.ipp - C.ipp_car
    C['kluck'] = (C.ipp_car * C.c_ongf - (C.c_g + C.c_a)) / C.n; C['d_car'] = (C.c_g + C.c_a) / C.n - C.ppg_car
    C = C.merge(base(y), on='pid', how='left').merge(toi_ly, on='pid', how='left')
    C['base_fp_h'] = sum(SC[c] * C['b_' + c] for c in ST)
    return C
def x0row(C, b, parts=False):
    isD = (C.F == 0).values; rh = b['rh']; toi_r = (C[f'S{rh}_toi'] / C[f'N{rh}']) if rh else C.o_toi / C.n
    role = ((toi_r / C.toi_ly).clip(.6, 1.6) ** b['r']).fillna(1.0); out = 0; P = {}
    for c in ST:
        h = b['H'][c]; S = C[f'S{h}_{c}'] if h else C['o_' + c]; N = C[f'N{h}'] if h else C.n
        k = KAPP[c] * np.where(isD, b['KD'][c], b['K'][c]); bb = C['b_' + c] * (role if c in ROLE else 1.0)
        P[c] = SC[c] * (k * bb + S) / (k + N); out = out + P[c]
    return (out, P) if parts else out
def toily(T):
    q = T.groupby('pid').agg(toi_ly=('toi', 'mean'), gp=('toi', 'size')); return q[q.gp >= 10][['toi_ly']].reset_index()
SKC = ['pid', 'gameId', 'gameDate', 'team', 'grp', 'toi', 'g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk', 'fp']
# ================= (a) controle sur 2025-26 : variables reconstruites vs table d'entrainement
sk = pd.read_pickle(L + 'sk.pkl')
Pq = P0.merge(sk[['pid', 'gameId', 'ppp', 'shp']], on=['pid', 'gameId'], how='left').fillna({'ppp': 0, 'shp': 0})
T25 = Pq[Pq.season == 2025][SKC].copy(); T25['fp'] = sum(SC[c] * T25[c] for c in ST)
C25 = feats(T25, 2025, toily(Pq[Pq.season == 2024]))
Q = pd.read_pickle(OUTD + 'Q_v3_train.pkl'); Q25 = Q[Q.season == 2025]
C25['X0sh'] = x0row(C25, chs[2025]); C25['X0h'] = x0row(C25, APP)
mm = Q25.merge(C25, on=['pid', 'n'], suffixes=('_q', '_c'))
print('controle 2025-26 :', len(Q25), 'lignes d entrainement,', len(mm), 'appariees')
for c in ['X0sh', 'X0h', 'base_fp_h', 'o_fp', 'fin', 'onl', 'ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all', 'toi_ly']:
    a, b_ = mm[c + '_q'], mm[c + '_c']; ok = a.notna() & b_.notna()
    print(f'  {c:10s} corr {a[ok].corr(b_[ok]):.5f}  ecart abs max {float((a[ok]-b_[ok]).abs().max()):.4f}  manquants q/c {int(a.isna().sum())}/{int(b_.isna().sum())}')
# ================= (b) 2026-27
s26 = sk[sk.season == 2026].copy(); s26['toi'] = s26.toi / 60
g26 = pd.read_pickle(OUTD + 'g26.pkl'); g26['toi'] = g26.toi  # deja en minutes
T26 = pd.concat([s26[s26.gameId < 2026020400][SKC], g26[g26.gameId >= 2026020400][SKC]], ignore_index=True)
T26['fp'] = sum(SC[c] * T26[c] for c in ST)
print('\n2026-27 : matchs', T26.gameId.nunique(), '| sk.pkl jusqu au', s26.gameDate.max(), '(match', s26.gameId.max(), ') ; complete par boxscores jusqu au', T26.gameDate.max())
print('  xG v3 : matchs couverts', pg3[pg3.gameId // 1000000 == 2026].gameId.nunique(), '| appariement', round(T26.merge(pg3, on=['pid', 'gameId'], how='left').ixg.notna().mean(), 4))
LY26 = toily(Pq[Pq.season == 2025])
def predict(C, which=('strange', 'xavier', 'strange_old', 'xavier_old')):
    C['X0h'] = x0row(C, APP); C['X0sh'] = x0row(C, chs[2026]); C['X0sh_old'] = x0row(C, chs[2025])
    for nm in which:
        pipe, cols, x0c = FIN[nm]; D = C.copy()
        if nm == 'strange_old': D['X0sh'] = C.X0sh_old
        C[nm] = D[x0c if nm != 'strange_old' else 'X0sh'] + pipe.predict(mk(D, cols))
    return C
V = feats(T26, 2026, LY26, cuts=(10, 20)); nb = len(V); V = V[V.b_g.notna()].copy()
print('  coupes n=10/20 :', nb, 'lignes ;', nb - len(V), 'sans base v7.1 (exclues)')
V = predict(V); V = V[V.m >= 5].copy(); print('  avec >= 5 matchs suivants :', len(V), V.groupby('n').size().to_dict(), '| matchs suivants moyens', V.groupby('n').m.mean().round(1).to_dict())
# d-1.1 fige de 2026-27 (r6_d2026.pkl, instantanes du lundi, donnees < date) : instantane le plus recent <= date du match suivant
D11 = pd.read_pickle(L + 'maison/r6_d2026.pkl')[['pid', 'date', 'fp_d11']]; D11['date'] = pd.to_datetime(D11.date)
V['next_dt'] = pd.to_datetime(V.next_date); V = V.sort_values('next_dt')
V = pd.merge_asof(V, D11.sort_values('date'), left_on='next_dt', right_on='date', by='pid', direction='backward', allow_exact_matches=True)
V['mix'] = .75 * V.strange + .25 * V.fp_d11
V.to_pickle(OUTD + 'verif_2026.pkl')
rng = np.random.default_rng(0)
def report(R, models, ref, label):
    R = R.reset_index(drop=True); grp = [i.values for _, i in R.groupby('pid').groups.items()]
    BS = [np.concatenate([grp[j] for j in rng.integers(0, len(grp), len(grp))]) for _ in range(2000)]
    W = R.m.values; e = {k: np.abs(R[v].values - R.y.values) * W for k, v in models.items()}
    print(f'\n{label} : {len(R)} projections, {R.pid.nunique()} joueurs ; erreur abs. moyenne en FP/match (ponderee par matchs suivants) ; ecart vs {ref}, IC 95 % (tirage de joueurs)')
    out = {}
    for k in models:
        d = e[k] - e[ref]; dd = np.array([d[i].sum() / W[i].sum() for i in BS]); base_ = e[k].sum() / W.sum()
        out[k] = (base_, d.sum() / W.sum(), np.percentile(dd, 2.5), np.percentile(dd, 97.5))
        print(f'  {k:34s} {base_:.4f}   {d.sum()/W.sum():+.4f} [{np.percentile(dd,2.5):+.4f} ; {np.percentile(dd,97.5):+.4f}]')
    return out
M = {'Doctor Strange (prod)': 'strange', 'Strange reglages 2025 + ridge <2025': 'strange_old', 'Professeur Xavier (formule app + xG v3)': 'xavier',
     'Xavier ridge <2025': 'xavier_old', 'formule app brute': 'X0h', 'formule Strange seule': 'X0sh'}
RES = {}
for n in (10, 20, None):
    R = V if n is None else V[V.n == n]; RES[n] = report(R, M, 'Professeur Xavier (formule app + xG v3)', f'n = {n if n else "10 + 20"}')
# placebo : corrections de Strange melangees entre joueurs (meme n)
V['corr_s'] = V.strange - V.X0sh; V['strange_pl'] = V.X0sh + V.groupby('n').corr_s.transform(lambda x: x.sample(frac=1, random_state=3).values)
report(V, {'Strange': 'strange', 'Strange placebo (corrections melangees)': 'strange_pl', 'Xavier': 'xavier'}, 'Xavier', 'placebo, n = 10 + 20')
Vd = V[V.fp_d11.notna()]
for n in (10, 20, None):
    R = Vd if n is None else Vd[Vd.n == n]
    RES[('d11', n)] = report(R, {'Strange 75 % + d-1.1 25 %': 'mix', 'Doctor Strange': 'strange', 'd-1.1': 'fp_d11', 'Xavier': 'xavier', 'formule app brute': 'X0h'}, 'Doctor Strange', f'sous-ensemble avec d-1.1, n = {n if n else "10 + 20"}')
pickle.dump(RES, open(OUTD + 'verif_res.pkl', 'wb'))
# ================= (c) projections courantes (dernier match de chaque patineur, donnees jusqu'au 22 dec.)
C = feats(T26, 2026, LY26, last=True); nb = len(C); C = C[C.b_g.notna()].copy(); print('\nprojections courantes :', nb, 'patineurs ;', nb - len(C), 'sans base v7.1')
C = predict(C, which=('strange', 'xavier'))
def contrib(pipe, D, cols):
    X = mk(D, cols); imp, sc, rd = pipe.named_steps['simpleimputer'], pipe.named_steps['standardscaler'], pipe.named_steps['ridge']
    Z = sc.transform(imp.transform(X)); names = list(X.columns) + [X.columns[i] + '__manq' for i in imp.indicator_.features_]
    Cn = pd.DataFrame(Z * rd.coef_, columns=names, index=D.index)
    root = lambda s: s.replace('__manq', '').replace('_x', '') if s not in ('n', 'F') else s
    return Cn.T.groupby([root(s) for s in names]).sum().T, rd.intercept_
FAM = {'contexte': ['X0sh', 'X0h', 'base_fp_h', 'o_fp', 'n', 'F'], 'xG': ['fin', 'onl'], 'chance_kodo': ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car'], 'merite': ['merit_pts', 'rk_t'], 'confiance': ['rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']}
CS, iS = contrib(FIN['strange'][0], C, FIN['strange'][1]); CX, iX = contrib(FIN['xavier'][0], C, FIN['xavier'][1])
assert np.allclose(C.X0sh + CS.sum(axis=1) + iS, C.strange) and np.allclose(C.X0h + CX.sum(axis=1) + iX, C.xavier)
_, PS = x0row(C, chs[2026], parts=True); _, PA = x0row(C, APP, parts=True)
for c in ST: C['f_' + c] = PS[c] - PA[c]
C['c_formule'] = C.X0sh - C.X0h
for f, cols in FAM.items():
    C['c_' + f] = CS[[c for c in cols if c in CS]].sum(axis=1) - CX[[c for c in cols if c in CX]].sum(axis=1)
C['c_contexte'] += iS - iX
for c in sum(FAM.values(), []):
    if c in CS: C['s_' + c] = CS[c]
C['ecart'] = C.strange - C.xavier
assert np.allclose(C.ecart, C[['c_formule'] + ['c_' + f for f in FAM]].sum(axis=1))
# noms, equipe, absences, blessures (ESPN, statut public au 23-25 dec.)
names = pd.concat([sk[sk.season >= 2024][['pid', 'name']], g26[['pid', 'name']]]).drop_duplicates('pid')
last = T26.sort_values('gameDate').groupby('pid').tail(1)[['pid', 'team', 'gameDate']].rename(columns={'gameDate': 'dernier_match'})
C = C.drop(columns=['team']).merge(names, on='pid', how='left').merge(last, on='pid')
tg = T26[['gameId', 'team', 'gameDate']].drop_duplicates()
C['matchs_equipe_manques'] = [int(((tg.team == r.team) & (tg.gameDate > r.dernier_match)).sum()) for r in C.itertuples()]
def norm(s): return unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower().replace('.', '').replace('-', ' ').strip()
inj = json.load(open(OUTD + 'raw/espn_injuries.json')); IJ = {}
for t in inj['injuries']:
    for x in t['injuries']:
        a = x['athlete']; IJ[norm(a['displayName'])] = (x['status'], (x.get('details') or {}).get('returnDate'), (x.get('details') or {}).get('type'))
        IJ.setdefault(norm(a['firstName'][0] + ' ' + a['lastName']), IJ[norm(a['displayName'])])
def st(nm):
    k = norm(nm); return IJ.get(k) or IJ.get(norm(k.split(' ')[0][0] + ' ' + ' '.join(k.split(' ')[1:])) if ' ' in k else k) or (None, None, None)
S3 = [st(n) for n in C.name]; C['espn_statut'] = [s[0] for s in S3]; C['espn_retour'] = [s[1] for s in S3]; C['espn_blessure'] = [s[2] for s in S3]
C['blesse_longue_duree'] = ((C.espn_statut.isin(['Injured Reserve', 'Out']) & (C.espn_retour.isna() | (C.espn_retour.fillna('9999') > '2027-01-10'))) | (C.matchs_equipe_manques >= 10)).map({True: 'oui', False: 'non'})
C['actif'] = ((C.matchs_equipe_manques <= 3) & (C.blesse_longue_duree == 'non')).map({True: 'oui', False: 'non'})
LAB = {'c_formule': 'formule (K, demi-vies, role)', 'c_contexte': 'contexte (niveau, n, poste)', 'c_xG': 'xG (fin, onl)', 'c_chance_kodo': 'chance Kodo', 'c_merite': 'merite', 'c_confiance': 'confiance de l entraineur'}
DESC = {'fin': lambda r: f"buts - xG {r.fin*r.n:+.1f} en {r.n} m.", 'onl': lambda r: f"buts eq. sur glace - xG {r.onl*r.n:+.1f}",
        'kluck': lambda r: f"points manques {r.kluck:+.2f}/m. (part {r.ipp:.2f} vs carriere {r.ipp_car:.2f})" if r.ipp == r.ipp and r.ipp_car == r.ipp_car else 'part des buts : pas d historique',
        'd_ipp': lambda r: f"part des buts {r.ipp:.2f} vs carriere {r.ipp_car:.2f}" if r.ipp_car == r.ipp_car else 'part des buts : pas d historique',
        'ipp': lambda r: f"part des buts {r.ipp:.2f}", 'ipp_car': lambda r: f"part de carriere {r.ipp_car:.2f}", 'd_car': lambda r: f"points/m. vs carriere {r.d_car:+.2f}",
        'merit_pts': lambda r: f"merite {r.merit_pts:+.0f} (rang TJ {r.rk_t:.0f})", 'rk_t': lambda r: f"rang de TJ {r.rk_t:.0f}",
        'rk5': lambda r: f"rang de TJ 5 derniers {r.rk5:.1f}", 'd_rk5': lambda r: f"rang de TJ {r.d_rk5:+.1f} vs 5 precedents", 'promo': lambda r: 'promu', 'demo': lambda r: 'retrograde',
        'rk_vs_all': lambda r: f"rang recent vs saison {r.rk_vs_all:+.1f}"}
def explain(r):
    comps = sorted(LAB, key=lambda c: -abs(getattr(r, c))); top = comps[0]; txt = f"{LAB[top]} {getattr(r, top):+.2f}"
    if top == 'c_formule':
        st_ = max(ST, key=lambda c: abs(getattr(r, 'f_' + c))); txt += f" (surtout {st_} {getattr(r, 'f_' + st_):+.2f} : matchs recents plus pesants / K par poste)"
    else:
        fam = top[2:]; vs = [c for c in FAM[fam] if 's_' + c in r._fields] if fam in FAM else []
        if vs:
            v = max(vs, key=lambda c: abs(getattr(r, 's_' + c))); txt += f" (surtout {v} {getattr(r, 's_' + v):+.2f}" + (f" : {DESC[v](r)}" if v in DESC else '') + ')'
    sec = comps[1]; return txt + f" ; puis {LAB[sec]} {getattr(r, sec):+.2f}"
C['explication'] = [explain(r) for r in C.itertuples()]
cols = ['pid', 'name', 'team', 'grp', 'n', 'dernier_match', 'matchs_equipe_manques', 'espn_statut', 'espn_retour', 'blesse_longue_duree', 'actif',
        'strange', 'xavier', 'ecart', 'X0sh', 'X0h', 'o_fp', 'base_fp_h', 'c_formule', 'c_contexte', 'c_xG', 'c_chance_kodo', 'c_merite', 'c_confiance'] + ['f_' + c for c in ST] + \
       ['fin', 'onl', 'ipp', 'ipp_car', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'rk_vs_all', 'explication']
OUT = C[C.n >= 5][cols].rename(columns={'name': 'nom', 'team': 'equipe', 'grp': 'poste', 'n': 'matchs_joues', 'strange': 'strange_fp_match', 'xavier': 'xavier_fp_match',
        'ecart': 'ecart_strange_moins_xavier', 'X0sh': 'formule_strange', 'X0h': 'formule_app', 'o_fp': 'fp_match_saison', 'base_fp_h': 'base_v71_fp_match'}).sort_values('strange_fp_match', ascending=False)
num = OUT.select_dtypes('number').columns.difference(['pid', 'matchs_joues', 'matchs_equipe_manques']); OUT[num] = OUT[num].round(3)
OUT['top30_ecart'] = ''
t30 = OUT[OUT.actif == 'oui'].ecart_strange_moins_xavier.abs().sort_values(ascending=False).index[:30]
OUT.loc[t30, 'top30_ecart'] = [str(i + 1) for i in range(30)]
OUT.to_csv(OUTD + 'projections_2026-27.csv', index=False)
T30 = OUT.loc[t30]; T30.to_csv(OUTD + 'top30_ecarts.csv', index=False)
print(len(OUT), 'patineurs (>= 5 matchs) ;', (OUT.actif == 'oui').sum(), 'actifs ;', (OUT.blesse_longue_duree == 'oui').sum(), 'blesses longue duree (exclus du top 30)')
print('ecart Strange - Xavier : moyenne', round(OUT.ecart_strange_moins_xavier.mean(), 3), '| ecart-type', round(OUT.ecart_strange_moins_xavier.std(), 3), '| corr', round(OUT.strange_fp_match.corr(OUT.xavier_fp_match), 4))
print('composantes moyennes |.| :', OUT[['c_formule', 'c_contexte', 'c_xG', 'c_chance_kodo', 'c_merite', 'c_confiance']].abs().mean().round(3).to_dict())
pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 140)
print(T30[['nom', 'equipe', 'poste', 'matchs_joues', 'strange_fp_match', 'xavier_fp_match', 'ecart_strange_moins_xavier', 'explication']].to_string(index=False))
