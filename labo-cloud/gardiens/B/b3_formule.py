"""gardiens_B etape 3 : GSAx dans la formule gardiens de l'app (reference = APP de revalidation/g6_reval.py, 0,684 FP/depart).
Situations, cible, erreur, bootstrap : IDENTIQUES a g6_reval.py (apres le 5e/10e/20e/30e depart ; erreur = sum(m|e|)/sum(m)).
APP (copie de g6_reval.py) : (80*base + FP saison)/(80 + MJ saison), base = moteur 6/3/1, Rg 50 (+ GAF 2021-2025).
Variante : base' = base + sum_j gamma_j * Gs_j, ou Gs_j = (6*X_{s-1} + 3*X_{s-2} + 1*X_{s-3} + wc*X_cur) / (Kg + 6*n_{s-1} + 3*n_{s-2} + n_{s-3} + wc*n_cur)
  X = GSAx total de la saison (somme par match), n = matchs avec la donnee (un match sans donnee est EXCLU, jamais compte 0) ;
  X_cur = saison en cours jusqu'au k-ieme depart inclus (anterieur aux departs predits). Gardien sans aucune donnee : Gs = 0 (= l'a priori, regression totale vers 0).
  C'est la forme de l'app (pjProjectGoalies_ : gamma * sx / (Kg + sw)), plus l'option wc (saison en cours).
Reglage (gamma, Kg, wc) : grille (gamma negatif permis : le GSAx peut servir a CORRIGER la chance contenue dans les FP passes), sur les saisons 2014..s-1 seulement (chronologique strict), meme critere que g6_reval (moyenne de m|e|).
Mesures : V4 all/5c5/sp/hd/reb (xG V4 maison), MP all/5c5/sp/hd (MoneyPuck), GSAA (% d'arrets de la ligue de la saison precedente)."""
import os, re, json, unicodedata, itertools, numpy as np, pandas as pd
L = '/home/claude/lab/'; OUT = '/home/claude/labo-cloud-wt/labo-cloud/gardiens/B/'
CUTS = (5, 10, 20, 30); lines = []
def P(*a): s = ' '.join(map(str, a)); print(s, flush=True); lines.append(s)
gl = pd.read_pickle(L + 'gl.pkl'); tg = pd.read_pickle(L + 'tg.pkl')
gl['date'] = pd.to_datetime(gl.gameDate); tg['date'] = pd.to_datetime(tg.date)
for c in ('wins', 'goalsAgainst', 'saves', 'shotsAgainst', 'shutouts', 'otLosses', 'gamesStarted', 'timeOnIce'): gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gl['fp'] = 3 * gl.wins - gl.goalsAgainst + 0.2 * gl.saves + 3 * gl.shutouts + gl.otLosses
gl['played'] = ((gl.timeOnIce > 0) | (gl.gamesStarted == 1)).astype(int)
gl = gl.sort_values(['gid', 'date', 'gameId']).reset_index(drop=True)
GS = gl.groupby(['gid', 'season']).agg(sa=('shotsAgainst', 'sum'), sv=('saves', 'sum'), fp=('fp', 'sum'), gp=('played', 'sum'))
g2 = gl.groupby(['gid', 'season']); gl['c_gp'] = g2.played.cumsum(); gl['c_fpall'] = g2.fp.cumsum()
st = gl[gl.gamesStarted == 1].copy()
st = st.sort_values(['gid', 'season', 'date', 'gameId']).reset_index(drop=True); g = st.groupby(['gid', 'season'])
st['k'] = g.cumcount() + 1; st['N'] = g.k.transform('max'); st['S_fp'] = g.fp.cumsum()
st['m'] = st.N - st.k; st['r_fp'] = (g.fp.transform('sum') - st.S_fp) / st.m.replace(0, np.nan)
S = st[st.k.isin(CUTS) & (st.season >= 2011)].copy()
# ---------- APP (copie g6_reval.py) ----------
def norm(s): s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
GAF = {}
for f in sorted(os.listdir(L + 'gaf')):
    yy = int(f[3:5]) + 2000; raw = open(L + 'gaf/' + f, encoding='utf-8-sig').read().splitlines()
    i0 = next(i for i, l in enumerate(raw) if l.replace('"', '').startswith('ADP'))
    d = pd.read_csv(L + 'gaf/' + f, skiprows=i0); d = d[d.POS == 'G']
    so = 'SO' if 'SO' in d else 'SHO'
    for c in ('GP', 'W', 'GA', 'SV', so, 'OTL'): d[c] = pd.to_numeric(d[c], errors='coerce')
    if i0 > 0 and d.GA.median() < 0:
        hdr = list(d.columns); w0 = pd.read_csv(L + 'gaf/' + f, nrows=1, header=None).iloc[0].tolist()
        for c in ('W', 'GA', 'SV', so, 'OTL'): d[c] = d[c] / float(w0[hdr.index(c)])
    d = d[d.GP > 0]; fpg = (3 * d.W - d.GA + .2 * d.SV + 3 * d[so] + d.OTL) / d.GP
    GAF[yy] = dict(zip(d.PLAYER.map(norm), fpg))
GSs = GS.reset_index(); lgfp = GSs[GSs.gp >= 20].groupby('season').apply(lambda x: x.fp.sum() / x.gp.sum(), include_groups=False)
def engine(gg, s, w=(6, 3, 1), Rg=50):
    lg = lgfp.get(s - 1, np.nan); num, den = Rg * lg, Rg; has = False
    for i, k_ in enumerate((1, 2, 3)):
        if (gg, s - k_) in GS.index:
            r = GS.loc[(gg, s - k_)]
            if r.gp: num += w[i] * r.fp; den += w[i] * r.gp; has = True
    return num / den if has else lg
NAME = gl.groupby('gid').goalieFullName.last().map(norm).to_dict()
S['eng'] = [engine(gg, s) for gg, s in zip(S.gid, S.season)]
S['gaf'] = [GAF.get(s, {}).get(NAME.get(gg), np.nan) for gg, s in zip(S.gid, S.season)]
S['app_base'] = np.where(S.gaf.notna(), .5 * (S.gaf - .5) + .5 * S.eng, S.eng)
S['APP'] = (80 * S.app_base + S.c_fpall) / (80 + S.c_gp)
S = S[S.r_fp.notna() & S.app_base.notna()].reset_index(drop=True)
# ---------- GSAx par match ----------
G = pd.read_pickle(L + 'gardiens_B/gg.pkl')
gm = gl.groupby(['gid', 'gameId', 'season', 'date']).agg(ga=('goalsAgainst', 'sum'), sa=('shotsAgainst', 'sum')).reset_index()
lgsv = (1 - gl.groupby('season').goalsAgainst.sum() / gl.groupby('season').shotsAgainst.sum()); gm['gsaa'] = gm.sa * (1 - gm.season.map(lambda s: lgsv.get(s - 1, np.nan))) - gm.ga   # buts attendus au % de la ligue - buts
gm = gm.merge(G.drop(columns=['season']), on=['gid', 'gameId'], how='left')
VARS = ['v4_all', 'v4_5c5', 'v4_sp', 'v4_hd', 'gsax_reb', 'mp_all', 'mp_5c5', 'mp_sp', 'mp_hd', 'gsaa']
for v in VARS: gm['n_' + v] = gm[v].notna().astype(float); gm[v] = gm[v].fillna(0)   # n = matchs AVEC la donnee
SEA = gm.groupby(['gid', 'season'])[VARS + ['n_' + v for v in VARS]].sum()
gm = gm.sort_values(['gid', 'season', 'date', 'gameId']); cc = gm.groupby(['gid', 'season'])[VARS + ['n_' + v for v in VARS]].cumsum()
CUR = pd.concat([gm[['gid', 'gameId']], cc], axis=1).set_index(['gid', 'gameId'])
key = list(zip(S.gid, S.season)); idx = SEA.index
for j, (lab, w) in enumerate(((1, 6), (2, 3), (3, 1))):
    kk = [(a, b - lab) for a, b in key]; sub = SEA.reindex(kk)
    for v in VARS: S[f'p{lab}_{v}'] = sub[v].fillna(0).values; S[f'pn{lab}_{v}'] = sub['n_' + v].fillna(0).values
cur = CUR.reindex(list(zip(S.gid, S.gameId)))
for v in VARS: S[f'c_{v}'] = cur[v].fillna(0).values; S[f'cn_{v}'] = cur['n_' + v].fillna(0).values
def Gs(D, v, Kg, wc):
    num = 6 * D[f'p1_{v}'] + 3 * D[f'p2_{v}'] + D[f'p3_{v}'] + wc * D[f'c_{v}']
    den = Kg + 6 * D[f'pn1_{v}'] + 3 * D[f'pn2_{v}'] + D[f'pn3_{v}'] + wc * D[f'cn_{v}']
    return (num / den.replace(0, np.nan)).fillna(0).values
def pred(D, vs, gam, Kg, wc):
    b = D.app_base.values.copy()
    for v, ga in zip(vs, gam): b = b + ga * Gs(D, v, Kg, wc)
    return (80 * b + D.c_fpall.values) / (80 + D.c_gp.values)
Etot = lambda p_, D: (np.abs(p_ - D.r_fp.values) * D.m.values).mean()
Eps = lambda p_, D: (np.abs(p_ - D.r_fp.values) * D.m.values).sum() / D.m.sum()
GAM = (-2, -1.5, -1, -.75, -.5, -.25, 0, .25, .5, 1, 1.5, 2, 3); KG = (0, 10, 25, 50, 100, 200, 400); WC = (0, 3, 6, 12)
def tune(D, vs):
    best = None
    if len(vs) == 1:
        for ga, Kg, wc in itertools.product(GAM, KG, WC):
            e = Etot(pred(D, vs, (ga,), Kg, wc), D)
            if best is None or e < best[0] - 1e-9: best = (e, (ga,), Kg, wc)
    else:
        for g1, g2_, Kg, wc in itertools.product(GAM, GAM, KG, WC):
            e = Etot(pred(D, vs, (g1, g2_), Kg, wc), D)
            if best is None or e < best[0] - 1e-9: best = (e, (g1, g2_), Kg, wc)
    return best[1:]
CANDS = {'MP all (app)': ['mp_all'], 'MP 5c5': ['mp_5c5'], 'MP haut danger': ['mp_hd'], 'MP 5c5 + AN/IN': ['mp_5c5', 'mp_sp'],
         'V4 all': ['v4_all'], 'V4 5c5': ['v4_5c5'], 'V4 haut danger': ['v4_hd'], 'V4 5c5 + AN/IN': ['v4_5c5', 'v4_sp'],
         'V4 rebonds': ['gsax_reb'], 'V4 all + rebonds': ['v4_all', 'gsax_reb'], 'MP all + V4 all': ['mp_all', 'v4_all'],
         'MP all + V4 rebonds': ['mp_all', 'gsax_reb'], 'GSAA (% arrets)': ['gsaa']}
R = S[S.season >= 2018].copy(); R = R[(R.season <= 2025) | (R.m >= 3)].reset_index(drop=True); PR = {}
for nm, vs in CANDS.items():
    col = np.zeros(len(R)); PR[nm] = {}
    for s in range(2018, 2027):
        tr = S[(S.season >= 2014) & (S.season < s) & (S.season <= 2025)]; p = tune(tr, vs); PR[nm][s] = p
        mk = (R.season == s).values; col[mk] = pred(R[mk], vs, *p)
    R[nm] = col; print(nm, 'ok', flush=True)
rng = np.random.default_rng(0)
def boot(D, col, ref='APP', B=2000):
    D = D.reset_index(drop=True); d = (np.abs(D[col] - D.r_fp) - np.abs(D[ref] - D.r_fp)).values * D.m.values; m = D.m.values
    G_ = [[ib[v] for v in D.iloc[ib].reset_index(drop=True).groupby('gid').indices.values()] for ib in [np.flatnonzero(D.season.values == s) for s in sorted(D.season.unique())]]
    out = []
    for _ in range(B):
        ii = np.concatenate([np.concatenate([g_[j] for j in rng.integers(0, len(g_), len(g_))]) for g_ in G_]); out.append(d[ii].sum() / m[ii].sum())
    return d.sum() / m.sum(), np.percentile(out, 2.5), np.percentile(out, 97.5)
EP = lambda c, D: (np.abs(D[c] - D.r_fp) * D.m).sum() / D.m.sum()
H = R[R.season <= 2025]; Z = R[R.season == 2026]
P(f'=== 2018-2025 : {len(H)} situations, {int(H.m.sum())} departs ; 2026-27 : {len(Z)} situations (m >= 3) ===')
P(f'APP (reference) : {EP("APP", H):.4f} ; 2026-27 {EP("APP", Z):.4f}')
P('variante | erreur 18-25 | - APP [IC 95 %] | saisons gagnees /8 | 2026-27 (- APP [IC]) | reglages (gamma, Kg, wc) par saison test')
for nm in CANDS:
    d0, lo, hi = boot(H, nm); won = sum(EP(nm, x) < EP('APP', x) for _, x in H.groupby('season')); z0, zl, zh = boot(Z, nm, B=1000)
    P(f'{nm:22s} | {EP(nm, H):.4f} | {d0:+.4f} [{lo:+.4f} ; {hi:+.4f}] | {won}/8 | {EP(nm, Z):.4f} ({z0:+.4f} [{zl:+.4f} ; {zh:+.4f}]) | ' + json.dumps({str(k): [list(v[0]), v[1], v[2]] for k, v in PR[nm].items()}))
P('\nDuels directs (2018-2025, IC bootstrap) :')
for a, b in (('V4 all', 'MP all (app)'), ('V4 5c5', 'MP 5c5'), ('V4 haut danger', 'MP haut danger'), ('V4 5c5 + AN/IN', 'MP all (app)'), ('V4 all + rebonds', 'MP all (app)'), ('MP all + V4 all', 'MP all (app)'), ('MP all + V4 rebonds', 'MP all (app)')):
    d0, lo, hi = boot(H, a, ref=b); won = sum(EP(a, x) < EP(b, x) for _, x in H.groupby('season')); z0, zl, zh = boot(Z, a, ref=b, B=1000)
    P(f'  {a} - {b} : {d0:+.4f} [{lo:+.4f} ; {hi:+.4f}], {won}/8 ; 2026-27 {z0:+.4f} [{zl:+.4f} ; {zh:+.4f}]')
P('\nPar saison (erreur FP/depart) :')
P('saison ' + ' | '.join(['APP'] + list(CANDS)))
for s, x in R.groupby('season'): P(f'{s} ' + ' | '.join(f'{EP(c, x):.3f}' for c in ['APP'] + list(CANDS)))
R.to_pickle(L + 'gardiens_B/situations.pkl'); open(OUT + 'b3_formule.txt', 'w').write('\n'.join(lines) + '\n')
