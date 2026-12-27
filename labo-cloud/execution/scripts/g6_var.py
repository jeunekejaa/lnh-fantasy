"""G6 : FP par depart des gardiens en cours de saison (decomposition decomp6), contre K20. Chronologique strict, saisons jugees 2018-2025 (+ verification 2026).
Situation = k-ieme depart du gardien dans la saison (k = 5, 10, 20, 30) ; cible r_fp = FP/depart sur ses departs suivants, m = departs restants.
FP d'un match : 3 V - BA + 0,2 ARR + 3 BL + 1 DP.  Moyennes de ligue = SAISON PRECEDENTE (lg_sv, lg_sa, lg_w).
  bsv = (b_s*b_sv + Kb*lg_sv) / (b_s + Kb)        b_s, b_sv : tirs et % d'arrets du gardien (3 saisons passees 1 ; 0,5 ; 0,25 + saison en cours)
  sa0 = b*tsa_ly + (1-b)*lg_sa ;  sa = (Ks*sa0 + c_tsa) / (Ks + kk)      tsa_ly : tirs accordes/match de l'equipe l'an passe ; c_tsa, kk : cumul et matchs de l'equipe
  w0  = a*tw_ly + (1-a)*lg_w ;    wp = clip((Kw*w0 + c_tw) / (Kw + kk), 0,15, 0,85)   tw_ly : victoires/match de l'equipe l'an passe ; c_tw : victoires de l'equipe
  so  = clip((c_SO + 0,12) / (k + 2), 0, 0,2) ;  otl = (c_OTL + 0,5) / (k + 5)          c_SO, c_OTL : blanchissages et DP du gardien, k = ses departs
  FP  = 3 wp + 0,2 sa bsv - sa (1 - bsv) + 3 so + otl
K20 (reference RECONSTRUITE) : (S_fp + 20 * prior) / (k + 20), prior = FP/depart des 3 saisons passees (1 ; 0,5 ; 0,25) ramene vers la ligue (25 departs).
Parametres Kb, Ks, Kw, a, b regles sur les saisons < s (descente par coordonnees). A retrouver : G6 17,672 vs K20 19,012.
Entrees : lab/gl.pkl, lab/tg.pkl (scripts/lab_base.py). Sorties : lab/g6/situations.pkl, lab/g6/reglages.json, lab/chaine_resultats/g6.txt"""
import os, json, numpy as np, pandas as pd
L = os.environ.get('LAB', '/home/claude/lab') + '/'; OD = L + 'g6/'; RD = L + 'chaine_resultats/'; os.makedirs(OD, exist_ok=True); os.makedirs(RD, exist_ok=True)
CUTS = tuple(int(x) for x in os.environ.get('G6_CUTS','5,10,20,30').split(',')); lines = []; V=os.environ.get('G6_V','')
def P(*a): s = ' '.join(map(str, a)); print(s, flush=True); lines.append(s)
gl = pd.read_pickle(L + 'gl.pkl'); tg = pd.read_pickle(L + 'tg.pkl')
gl['date'] = pd.to_datetime(gl.gameDate if 'gameDate' in gl else gl.date); tg['date'] = pd.to_datetime(tg.date)
for c in ('wins', 'goalsAgainst', 'saves', 'shotsAgainst', 'shutouts', 'otLosses', 'gamesStarted'): gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gl['fp'] = 3 * gl.wins - gl.goalsAgainst + 0.2 * gl.saves + 3 * gl.shutouts + gl.otLosses
tg = tg.sort_values(['season', 'team', 'date', 'gameId']); g_ = tg.groupby(['season', 'team'])
tg['kk'] = g_.cumcount() + 1; tg['c_tsa'] = g_.sa.cumsum(); tg['c_tw'] = g_.wins.cumsum()
TS = tg.groupby(['season', 'team']).agg(sa=('sa', 'mean'), w=('wins', 'mean')).reset_index()
LG = pd.DataFrame({'lg_sa': tg.groupby('season').sa.mean(), 'lg_w': tg.groupby('season').wins.mean(),
                   'lg_sv': 1 - gl.groupby('season').goalsAgainst.sum() / gl.groupby('season').shotsAgainst.sum(),
                   'lg_fps': (gl if 'gp' in V else gl[gl.gamesStarted == 1]).groupby('season').fp.mean()})
GS = gl.groupby(['gid', 'season']).agg(sa=('shotsAgainst', 'sum'), sv=('saves', 'sum'), fp=('fp', lambda x: x[gl.loc[x.index, 'gamesStarted'] == 1].sum()), st=('gamesStarted', 'sum'), fpa=('fp','sum'), gp=('fp','size'))
if 'gp' in V: GS['fp'] = GS.fpa; GS['st'] = GS.gp
st = (gl if 'gp' in V else gl[gl.gamesStarted == 1]).merge(tg[['season', 'gameId', 'team', 'kk', 'c_tsa', 'c_tw']], on=['season', 'gameId', 'team'], how='left')
st = st.sort_values(['gid', 'season', 'date', 'gameId']).reset_index(drop=True); g = st.groupby(['gid', 'season'])
st['k'] = g.cumcount() + 1; st['N'] = g.k.transform('max')
for c, o in (('wins', 'c_w'), ('shutouts', 'c_SO'), ('otLosses', 'c_OTL'), ('fp', 'S_fp'), ('shotsAgainst', 'c_sa'), ('saves', 'c_sv')): st[o] = g[c].cumsum()
st['m'] = st.N - st.k; st['r_fp'] = (g.fp.transform('sum') - st.S_fp) / st.m.replace(0, np.nan)
if V.startswith('team'):
    TT = tg.set_index(['season', 'team', 'kk'])[['c_tsa', 'c_tw']]; parts = []
    for n in CUTS:
        x = st[st.kk <= n].groupby(['gid', 'season', 'team']).tail(1).copy(); x['kk'] = n
        j = TT.reindex(pd.MultiIndex.from_arrays([x.season, x.team, x.kk])); x['c_tsa'] = j.c_tsa.values; x['c_tw'] = j.c_tw.values
        x['cut'] = n; parts.append(x)
    S = pd.concat(parts); S = S[(S.season >= 2011) & S.c_tsa.notna() & (S.m > 0)].copy()
    if V == 'team10': S = S[S.k >= 3].copy()
else:
    S = st[st.k.isin(CUTS) & (st.season >= 2011)].copy()
def hist(row_g, s):
    a = b = f = n = 0.0
    for k_, w in ((1, 1), (2, .5), (3, .25)):
        if (row_g, s - k_) in GS.index: r = GS.loc[(row_g, s - k_)]; a += w * r.sa; b += w * r.sv; f += w * r.fp; n += w * r.st
    return a, b, f, n
H = np.array([hist(gg, s) for gg, s in zip(S.gid, S.season)]); S['h_sa'], S['h_sv'], S['h_fp'], S['h_st'] = H.T
S['b_s'] = S.h_sa + S.c_sa; S['b_sv'] = (S.h_sv + S.c_sv) / S.b_s.replace(0, np.nan)
prev = LG.copy(); prev.index = prev.index + 1; S = S.join(prev, on='season')
ly = TS.copy(); ly['season'] += 1; S = S.merge(ly.rename(columns={'sa': 'tsa_ly', 'w': 'tw_ly'}), on=['season', 'team'], how='left')
S['tsa_ly'] = S.tsa_ly.fillna(S.lg_sa); S['tw_ly'] = S.tw_ly.fillna(S.lg_w)
S = S[S.lg_sv.notna()].reset_index(drop=True)
if 'own' in V: S['c_tsa'] = S.c_sa; S['c_tw'] = S.c_w; S['kk'] = S.k
def g6(D, p):
    bsv = ((D.b_s * D.b_sv.fillna(0)) + p['Kb'] * D.lg_sv) / (D.b_s + p['Kb'])
    sa0 = p['b'] * D.tsa_ly + (1 - p['b']) * D.lg_sa; sa = (p['Ks'] * sa0 + D.c_tsa) / (p['Ks'] + D.kk)
    w0 = p['a'] * D.tw_ly + (1 - p['a']) * D.lg_w; wp = ((p['Kw'] * w0 + D.c_tw) / (p['Kw'] + D.kk)).clip(.15, .85)
    so = ((D.c_SO + .12) / (D.k + 2)).clip(0, .2); otl = (D.c_OTL + .5) / (D.k + 5)
    return 3 * wp + .2 * sa * bsv - sa * (1 - bsv) + 3 * so + otl
def k20(D, K=20):
    prior = D.lg_fps if V.endswith('lg') else (D.h_fp + 25 * D.lg_fps) / (D.h_st + 25); return (D.S_fp + K * prior) / (D.k + K)
E = lambda p_, D: (np.abs(p_ - D.r_fp) * D.m)[D.r_fp.notna()].mean()
GRID = dict(Kb=(250, 500, 1000, 2000, 4000, 8000, 16000, 32000), Ks=(2, 5, 10, 20, 40, 80), Kw=(5, 10, 20, 40, 80, 160, 320), a=(0, .25, .5, .75, 1), b=(0, .25, .5, .75, 1))
def tune(D):
    p = dict(Kb=1000, Ks=20, Kw=40, a=.5, b=.5); cur = E(g6(D, p), D)
    for _ in range(3):
        for k_, vals in GRID.items():
            for v in vals:
                q = {**p, k_: v}; e = E(g6(D, q), D)
                if e < cur - 1e-9: p, cur = q, e
    return p
TR = S[S.season <= 2025]; R = []; PR = {}
for s in list(range(2018, 2026)) + ([2026] if (S.season == 2026).any() else []):
    p = tune(TR[TR.season < s]); PR[s] = p; te = S[S.season == s].copy(); te['G6'] = g6(te, p); te['K20'] = k20(te); R.append(te)
R = pd.concat(R, ignore_index=True); H_ = R[R.season <= 2025]
P(f'G6 gardiens, 2018-2025, {len(H_)} situations : G6 {E(H_.G6, H_):.3f} | K20 {E(H_.K20, H_):.3f}   (a retrouver : G6 17,672 vs K20 19,012)')
d = (np.abs(H_.G6 - H_.r_fp) - np.abs(H_.K20 - H_.r_fp)) * H_.m; d = d[H_.r_fp.notna()]
rng = np.random.default_rng(0); grp = list(H_[H_.r_fp.notna()].reset_index(drop=True).groupby('gid').indices.values()); dv = d.values
bs = [dv[np.concatenate([grp[j] for j in rng.integers(0, len(grp), len(grp))])].mean() for _ in range(1000)]
P(f'  G6 - K20 : {dv.mean():+.3f} [{np.percentile(bs,2.5):+.3f} ; {np.percentile(bs,97.5):+.3f}] ; saisons gagnees', sum(E(x.G6, x) < E(x.K20, x) for _, x in H_.groupby('season')), '/ 8')
for s, x in H_.groupby('season'): P(f'  {s} G6 {E(x.G6, x):.3f} K20 {E(x.K20, x):.3f} n={len(x)}')
if (R.season == 2026).any(): x = R[(R.season == 2026) & (R.m >= 3)]; P(f'2026-27 (verification, departs suivants deja joues, m >= 3) : G6 {E(x.G6, x):.3f} | K20 {E(x.K20, x):.3f} n={len(x)}')
P('reglages :', json.dumps({str(k): v for k, v in PR.items()}))
R.to_pickle(OD + 'situations.pkl'); json.dump({str(k): v for k, v in PR.items()}, open(OD + 'reglages.json', 'w'), indent=1); open(RD + 'g6.txt', 'w').write('\n'.join(lines) + '\n')
