"""Revalidation G6 (28 dec. 2026) : G6 contre trois references ECRITES, chronologique strict.
Situations (comme g6.py) : apres le k-ieme depart d'un gardien dans la saison, k = 5, 10, 20, 30.
Cible r_fp = FP par depart sur ses departs SUIVANTS de la saison (2026-27 : departs suivants deja joues, m >= 3).
Toutes les predictions n'utilisent que des matchs <= le k-ieme depart (donc anterieurs aux departs predits).
References :
 APP  = ce que l'app fait (src/App.gs modelGoalie_ + Projection.gs pjProjectGoalies_) :
        FP/match = (80*base + n*fpg) / (80 + n), n = matchs JOUES cette saison (releve comprise), fpg = FP par match joue.
        base = moteur : (Rg*lg + sum w_i*FP_i) / (Rg + sum w_i*MJ_i), 3 saisons passees, w = 6/3/1, Rg = 50 (PJ.G_DEFAULT),
               lg = FP/MJ des gardiens de 20 MJ+ la saison passee ; GSAx gamma = 0 (defaut ; le reglage reel est dans les proprietes du script).
        avec GAF (saisons 2021-2025 seulement, fichiers lab/gaf) : base = 0,5*(GAF - 0,5) + 0,5*moteur (G_DEFAULT gafW 0,5, gafB -0,5).
        NON reproduit : B.gk.b (biais du backtest, inconnu -> 0), poids GAF/biais re-regles en saison, GAF 2026-27 (absent du labo),
        GAF 2018-2020 (absent) -> moteur seul ces saisons-la.
 K20  = moyenne simple des FP de ses 20 derniers departs (toutes saisons confondues, jusqu'au k-ieme inclus) ;
        moins de 20 departs en carriere : moyenne de ceux qu'il a (k >= 5, donc jamais vide). Aucune regression.
 SAIS = moyenne de la saison : FP des k departs / k.
Erreur : par depart = sum(m*|pred - r_fp|) / sum(m) (FP par depart, ponderee par les departs restants) ; aussi « total » = moyenne de m*|e| (metrique de g6.py).
IC : bootstrap par gardien (2000 tirages), par saison et global 2018-2025 (strates = saisons).
Entrees : lab/gl.pkl, lab/tg.pkl, lab/gaf/*.csv. Sorties : revalidation/g6_reval.txt, lab/revalidation/g6_situations.pkl"""
import os, re, json, unicodedata, numpy as np, pandas as pd
L = '/home/claude/lab/'; OUT = os.path.dirname(os.path.abspath(__file__)) + '/'; os.makedirs(L + 'revalidation', exist_ok=True)
CUTS = (5, 10, 20, 30); lines = []
def P(*a): s = ' '.join(map(str, a)); print(s, flush=True); lines.append(s)
gl = pd.read_pickle(L + 'gl.pkl'); tg = pd.read_pickle(L + 'tg.pkl')
gl['date'] = pd.to_datetime(gl.gameDate); tg['date'] = pd.to_datetime(tg.date)
for c in ('wins', 'goalsAgainst', 'saves', 'shotsAgainst', 'shutouts', 'otLosses', 'gamesStarted', 'timeOnIce'): gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gl['fp'] = 3 * gl.wins - gl.goalsAgainst + 0.2 * gl.saves + 3 * gl.shutouts + gl.otLosses
gl['played'] = ((gl.timeOnIce > 0) | (gl.gamesStarted == 1)).astype(int)
gl = gl.sort_values(['gid', 'date', 'gameId']).reset_index(drop=True)
# ---------- G6 : variables et formule identiques a chaine/g6.py ----------
tg = tg.sort_values(['season', 'team', 'date', 'gameId']); g_ = tg.groupby(['season', 'team'])
tg['kk'] = g_.cumcount() + 1; tg['c_tsa'] = g_.sa.cumsum(); tg['c_tw'] = g_.wins.cumsum()
TS = tg.groupby(['season', 'team']).agg(sa=('sa', 'mean'), w=('wins', 'mean')).reset_index()
LG = pd.DataFrame({'lg_sa': tg.groupby('season').sa.mean(), 'lg_w': tg.groupby('season').wins.mean(),
                   'lg_sv': 1 - gl.groupby('season').goalsAgainst.sum() / gl.groupby('season').shotsAgainst.sum()})
GS = gl.groupby(['gid', 'season']).agg(sa=('shotsAgainst', 'sum'), sv=('saves', 'sum'), fp=('fp', 'sum'), gp=('played', 'sum'))
# matchs joues cette saison (pour APP) : cumul jusqu'a chaque match
g2 = gl.groupby(['gid', 'season']); gl['c_gp'] = g2.played.cumsum(); gl['c_fpall'] = g2.fp.cumsum()
# 20 derniers departs (toutes saisons)
stall = gl[gl.gamesStarted == 1].copy(); ga = stall.groupby('gid').fp
stall['k20'] = ga.transform(lambda x: x.rolling(20, min_periods=1).mean())
st = stall.merge(tg[['season', 'gameId', 'team', 'kk', 'c_tsa', 'c_tw']], on=['season', 'gameId', 'team'], how='left')
st = st.sort_values(['gid', 'season', 'date', 'gameId']).reset_index(drop=True); g = st.groupby(['gid', 'season'])
st['k'] = g.cumcount() + 1; st['N'] = g.k.transform('max')
for c, o in (('shutouts', 'c_SO'), ('otLosses', 'c_OTL'), ('fp', 'S_fp'), ('shotsAgainst', 'c_sa'), ('saves', 'c_sv')): st[o] = g[c].cumsum()
st['m'] = st.N - st.k; st['r_fp'] = (g.fp.transform('sum') - st.S_fp) / st.m.replace(0, np.nan)
S = st[st.k.isin(CUTS) & (st.season >= 2011)].copy()
def hist(gg, s):
    a = b = 0.0
    for k_, w in ((1, 1), (2, .5), (3, .25)):
        if (gg, s - k_) in GS.index: r = GS.loc[(gg, s - k_)]; a += w * r.sa; b += w * r.sv
    return a, b
H = np.array([hist(gg, s) for gg, s in zip(S.gid, S.season)]); S['h_sa'], S['h_sv'] = H.T
S['b_s'] = S.h_sa + S.c_sa; S['b_sv'] = (S.h_sv + S.c_sv) / S.b_s.replace(0, np.nan)
prev = LG.copy(); prev.index = prev.index + 1; S = S.join(prev, on='season')
ly = TS.copy(); ly['season'] += 1; S = S.merge(ly.rename(columns={'sa': 'tsa_ly', 'w': 'tw_ly'}), on=['season', 'team'], how='left')
S['tsa_ly'] = S.tsa_ly.fillna(S.lg_sa); S['tw_ly'] = S.tw_ly.fillna(S.lg_w)
S = S[S.lg_sv.notna()].reset_index(drop=True)
def g6(D, p):
    bsv = ((D.b_s * D.b_sv.fillna(0)) + p['Kb'] * D.lg_sv) / (D.b_s + p['Kb'])
    sa0 = p['b'] * D.tsa_ly + (1 - p['b']) * D.lg_sa; sa = (p['Ks'] * sa0 + D.c_tsa) / (p['Ks'] + D.kk)
    w0 = p['a'] * D.tw_ly + (1 - p['a']) * D.lg_w; wp = ((p['Kw'] * w0 + D.c_tw) / (p['Kw'] + D.kk)).clip(.15, .85)
    so = ((D.c_SO + .12) / (D.k + 2)).clip(0, .2); otl = (D.c_OTL + .5) / (D.k + 5)
    return 3 * wp + .2 * sa * bsv - sa * (1 - bsv) + 3 * so + otl
Etot = lambda p_, D: (np.abs(p_ - D.r_fp) * D.m)[D.r_fp.notna()].mean()
GRID = dict(Kb=(250, 500, 1000, 2000, 4000, 8000, 16000, 32000), Ks=(2, 5, 10, 20, 40, 80), Kw=(5, 10, 20, 40, 80, 160, 320), a=(0, .25, .5, .75, 1), b=(0, .25, .5, .75, 1))
def tune(D):
    p = dict(Kb=1000, Ks=20, Kw=40, a=.5, b=.5); cur = Etot(g6(D, p), D)
    for _ in range(3):
        for k_, vals in GRID.items():
            for v in vals:
                q = {**p, k_: v}; e = Etot(g6(D, q), D)
                if e < cur - 1e-9: p, cur = q, e
    return p
# ---------- APP ----------
def norm(s): s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
GAF = {}
for f in sorted(os.listdir(L + 'gaf')):
    yy = int(f[3:5]) + 2000; raw = open(L + 'gaf/' + f, encoding='utf-8-sig').read().splitlines()
    i0 = next(i for i, l in enumerate(raw) if l.replace('"', '').startswith('ADP'))
    d = pd.read_csv(L + 'gaf/' + f, skiprows=i0); d = d[d.POS == 'G']
    so = 'SO' if 'SO' in d else 'SHO'
    for c in ('GP', 'W', 'GA', 'SV', so, 'OTL'): d[c] = pd.to_numeric(d[c], errors='coerce')
    if i0 > 0 and d.GA.median() < 0:   # gaf2122 : 1re ligne = bareme de GAF, colonnes deja en points -> on divise par le bareme pour retrouver les stats
        hdr = list(d.columns); w0 = pd.read_csv(L + 'gaf/' + f, nrows=1, header=None).iloc[0].tolist()
        for c in ('W', 'GA', 'SV', so, 'OTL'): d[c] = d[c] / float(w0[hdr.index(c)])
    d = d[d.GP > 0]; fpg = (3 * d.W - d.GA + .2 * d.SV + 3 * d[so] + d.OTL) / d.GP
    GAF[yy] = dict(zip(d.PLAYER.map(norm), fpg))
P('GAF gardiens par saison :', {k: len(v) for k, v in GAF.items()})
GSs = GS.reset_index(); lgfp = GSs[GSs.gp >= 20].groupby('season').apply(lambda x: x.fp.sum() / x.gp.sum(), include_groups=False)
def engine(gg, s, w=(6, 3, 1), Rg=50):
    lg = lgfp.get(s - 1, np.nan); num, den = Rg * lg, Rg; has = False
    for i, k_ in enumerate((1, 2, 3)):
        if (gg, s - k_) in GS.index:
            r = GS.loc[(gg, s - k_)]
            if r.gp: num += w[i] * r.fp; den += w[i] * r.gp; has = True
    return num / den if has else lg   # jamais vu : l'app n'a pas de moteur -> GAF seul ou 3,6 ; ici ligue (note)
NAME = gl.groupby('gid').goalieFullName.last().map(norm).to_dict()
S['eng'] = [engine(gg, s) for gg, s in zip(S.gid, S.season)]
S['gaf'] = [GAF.get(s, {}).get(NAME.get(gg), np.nan) for gg, s in zip(S.gid, S.season)]
S['app_base'] = np.where(S.gaf.notna(), .5 * (S.gaf - .5) + .5 * S.eng, S.eng)
cg = gl[['gid', 'season', 'gameId', 'c_gp', 'c_fpall']]; S = S.drop(columns=['c_gp', 'c_fpall'], errors='ignore').merge(cg, on=['gid', 'season', 'gameId'], how='left')
S['APP'] = (80 * S.app_base + S.c_fpall) / (80 + S.c_gp)
S['K20'] = S.k20; S['SAIS'] = S.S_fp / S.k
# ---------- evaluation ----------
R = []; PR = {}
for s in list(range(2018, 2027)):
    p = tune(S[(S.season < s) & (S.season <= 2025)]); PR[s] = p; te = S[S.season == s].copy(); te['G6'] = g6(te, p); R.append(te)
R = pd.concat(R, ignore_index=True); R = R[R.r_fp.notna()]
R = R[(R.season <= 2025) | (R.m >= 3)].reset_index(drop=True)
REFS = ('APP', 'K20', 'SAIS')
Eps = lambda col, D: (np.abs(D[col] - D.r_fp) * D.m).sum() / D.m.sum()
rng = np.random.default_rng(0)
def boot(D, col, B=2000, strat=False):
    d = (np.abs(D.G6 - D.r_fp) - np.abs(D[col] - D.r_fp)).values * D.m.values; m = D.m.values
    out = []
    if strat:
        idx_by = [np.array(D.reset_index(drop=True).index[D.reset_index(drop=True).season == s]) for s in sorted(D.season.unique())]
        G_ = [[ib[v] for v in D.reset_index(drop=True).iloc[ib].reset_index(drop=True).groupby('gid').indices.values()] for ib in idx_by]
        for _ in range(B):
            ii = np.concatenate([np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))]) for g in G_]); out.append(d[ii].sum() / m[ii].sum())
    else:
        G_ = list(D.reset_index(drop=True).groupby('gid').indices.values())
        for _ in range(B):
            ii = np.concatenate([G_[j] for j in rng.integers(0, len(G_), len(G_))]); out.append(d[ii].sum() / m[ii].sum())
    return d.sum() / m.sum(), np.percentile(out, 2.5), np.percentile(out, 97.5)
H_ = R[R.season <= 2025]
P(f'\n=== 2018-2025 : {len(H_)} situations, {H_.m.sum()} departs predits ===')
P('Erreur FP par depart : ' + ' | '.join(f'{c} {Eps(c, H_):.4f}' for c in ('G6',) + REFS))
P('(metrique g6.py, moyenne de m*|e|) : ' + ' | '.join(f'{c} {Etot(H_[c], H_):.3f}' for c in ('G6',) + REFS))
for c in REFS:
    d0, lo, hi = boot(H_, c, strat=True); won = sum(Eps('G6', x) < Eps(c, x) for _, x in H_.groupby('season'))
    P(f'  G6 - {c} : {d0:+.4f} FP/depart [{lo:+.4f} ; {hi:+.4f}] ({100*d0/Eps(c,H_):+.1f} %), saisons gagnees {won}/8')
P('\nPar saison (erreur FP/depart ; G6 - ref [IC 95 % bootstrap par gardien]) :')
for s, x in R.groupby('season'):
    row = f'  {s} n={len(x):3d} G6 {Eps("G6", x):.3f}'
    for c in REFS:
        d0, lo, hi = boot(x, c, B=1000); row += f' | {c} {Eps(c, x):.3f} ({d0:+.3f} [{lo:+.3f};{hi:+.3f}])'
    P(row + ('   <- 2026-27 a date, m>=3' if s == 2026 else ''))
P('\nAPP avec GAF (2021-2025) seulement :')
x = H_[H_.season >= 2021]; d0, lo, hi = boot(x, 'APP', strat=True)
P(f'  G6 {Eps("G6", x):.4f} vs APP {Eps("APP", x):.4f} : {d0:+.4f} [{lo:+.4f} ; {hi:+.4f}], part avec GAF {x.gaf.notna().mean():.0%}')
P('\nReglages G6 (appris sur saisons < s) :', json.dumps({str(k): v for k, v in PR.items()}))
R.to_pickle(L + 'revalidation/g6_situations.pkl'); open(OUT + 'g6_reval.txt', 'w').write('\n'.join(lines) + '\n')
