# Idee 11 (Kodo rejette la forme recente) : quelle part du gain de Doctor Strange vient des demi-vies ?
# Variantes de la formule v4 (memes K / re-reglees), Strange complet (ridge) par-dessus, reste de saison + 20 matchs suivants (duel4h).
# Placebo : meme demi-vie mais ordre des matchs deja joues brasse (garde les totaux, detruit la recence).
import numpy as np, pandas as pd, pickle, sys, time
exec(open("/home/claude/scripts/x0_v7ps.py").read().split("def tune(tr):")[0])
sys.path.insert(0, '/home/claude/scripts'); from famtest import mk
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
OUT = L + 'kodo_idees/11_forme_recente/'
set_base(B7, 1.0)
chs = pickle.load(open(L + 'kodo12/x0_v7ps.pkl', 'rb')); REF = {s: chs[('v7.1 par stat', s)] for s in range(2018, 2026)}
NEW = ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car', 'merit_pts', 'rk_t', 'rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']
COLS = ['XV', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl'] + NEW
Q0 = pd.read_pickle(L + 'kodo12/OF9_honnete.pkl')
RC_true = dict(RC)

# ---- placebo : RC avec ordre brasse parmi les n premiers matchs
def build_rc_shuffled(seed=11):
    rng = np.random.default_rng(seed); out = {0: RC_true[0]}
    P['_u'] = rng.random(len(P)); P['_key'] = P.pid.astype(np.int64) * 10000 + P.season
    D0 = pd.DataFrame({'pid': P.pid.values[cutm], 'season': P.season.values[cutm], 'n': P.k.values[cutm]})
    for hl in HLS[1:]:
        lam = 0.5 ** (1 / hl); parts = []
        for n in (5, 10, 20, 30, 50):
            sub = P[P.k <= n].copy(); sub['_r'] = sub.groupby('_key')._u.rank(method='first')
            w = lam ** (n - sub._r.values); d = pd.DataFrame({'pid': sub.pid.values, 'season': sub.season.values, 'n': n, 'N': w})
            for c in ST + ['toi']: d['S_' + c] = w * sub[c].values.astype(float)
            parts.append(d.groupby(['pid', 'season', 'n'], as_index=False).sum())
        d = D0.merge(pd.concat(parts), on=['pid', 'season', 'n'], how='left')
        out[hl] = idx.merge(d, on=['pid', 'season', 'n'], how='left')
    return out

def Xof(chd, rc=None):
    global RC
    if rc is not None: RC = rc
    X = np.full(len(O), np.nan)
    for s in range(2016, 2026):
        b = chd[max(s, 2018)]; m_ = (O.season == s).values; X[m_] = x0(b['K'], b['KD'], b['H'], b['r'], b['rh'], 0)[m_]
    RC = RC_true; return X

def strange(X):
    Q = Q0.drop(columns=['XV'], errors='ignore').merge(pd.DataFrame({'pid': O.pid, 'season': O.season, 'n': O.n, 'XV': X}), on=['pid', 'season', 'n'])
    out = []
    for s in range(2018, 2026):
        tr = Q[(Q.season < s) & Q.r_fp.notna()]; te = Q[Q.season == s].copy()
        m = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50)).fit(mk(tr, COLS), tr.r_fp - tr.XV, ridge__sample_weight=tr.m)
        te['rF'] = te.XV + m.predict(mk(te, COLS)); out.append(te[['pid', 'season', 'n', 'r_fp', 'm', 'XV', 'rF']])
    return pd.concat(out).sort_values(['pid', 'season', 'n']).reset_index(drop=True)

def tune(tr, hls, rhs):
    b = dict(K={c: 1 for c in ST}, KD={c: 1 for c in ST}, H={c: 0 for c in ST}, r=0.5, rh=rhs[0], ksh=0)
    f = lambda b: err(x0(b['K'], b['KD'], b['H'], b['r'], b['rh'], 0), tr); cur = f(b)
    for it in range(2):
        for c in ST:
            for h in hls:
                b2 = {**b, 'H': {**b['H'], c: h}}; e = f(b2)
                if e < cur - 1e-6: b, cur = b2, e
            for km in GK:
                for kk in ('K', 'KD'):
                    b2 = {**b, kk: {**b[kk], c: km}}; e = f(b2)
                    if e < cur - 1e-6: b, cur = b2, e
        for r in (0, .25, .5, .75):
            for rh in rhs:
                b2 = {**b, 'r': r, 'rh': rh}; e = f(b2)
                if e < cur - 1e-6: b, cur = b2, e
    return b

def mod(f): return {s: f(dict(b, H=dict(b['H']))) for s, b in REF.items()}
def setH0(b, c=None):
    for k in ([c] if c else ST): b['H'][k] = 0
    return b
V = {'REF Strange (demi-vies)': REF,
     'meme K, demi-vies stats = 0 (role recent garde)': mod(lambda b: setH0(b)),
     'meme K, role recent = 0 seulement': mod(lambda b: dict(b, rh=0)),
     'meme K, AUCUNE recence (stats + role)': mod(lambda b: dict(setH0(b), rh=0))}
for c in ST: V[f'meme K, demi-vie {c} = 0'] = mod(lambda b, c=c: setH0(b, c))
t = time.time(); TUNED = {}
for lab, hls, rhs in (('re-regle AVEC demi-vies (controle)', HLS, (0, 20, 10)), ('re-regle SANS demi-vie stats (role recent permis)', (0,), (0, 20, 10)), ('re-regle SANS AUCUNE recence', (0,), (0,))):
    TUNED[lab] = {s: tune((O.season < s).values, hls, rhs) for s in range(2018, 2026)}; V[lab] = TUNED[lab]
    print(lab, f'{time.time()-t:.0f}s', {s: (b['H'], b['rh']) for s, b in TUNED[lab].items() if s in (2018, 2025)}, flush=True)
pickle.dump(TUNED, open(OUT + 'reglages_variantes.pkl', 'wb'))
RCp = build_rc_shuffled()
# ---- reste de saison
RES = {lab: strange(Xof(chd)) for lab, chd in V.items()}
RES['PLACEBO : demi-vies REF, ordre des matchs brasse'] = strange(Xof(REF, RCp))
ref = RES['REF Strange (demi-vies)']; eR = ((ref.rF - ref.r_fp).abs() * ref.m).values
rng = np.random.default_rng(0); grp = {p: i.values for p, i in ref.groupby('pid').groups.items()}; keys = list(grp)
BS = [np.concatenate([grp[keys[i]] for i in rng.integers(0, len(keys), len(keys))]) for _ in range(1000)]
rows = []
print(f"\nRESTE DE SAISON (erreur ponderee, Strange complet ; diff = variante - REF ; + = la variante est PIRE, donc la recence aidait)")
for lab, R in RES.items():
    assert (R[['pid', 'season', 'n']].values == ref[['pid', 'season', 'n']].values).all()
    e = ((R.rF - R.r_fp).abs() * R.m).values; ef = ((R.XV - R.r_fp).abs() * R.m).values; d = e - eR; dd = [d[i].mean() for i in BS]
    w = sum(d[R.season.values == s].mean() > 0 for s in range(2018, 2026))
    rows.append(dict(horizon='reste', variante=lab, err=e.mean(), err_formule=ef.mean(), diff=d.mean(), lo=np.percentile(dd, 2.5), hi=np.percentile(dd, 97.5), saisons_recence_gagne=w))
    print(f"  {lab:52s} Strange {e.mean():.3f} (formule seule {ef.mean():.3f}) diff {d.mean():+.3f} [{np.percentile(dd,2.5):+.3f};{np.percentile(dd,97.5):+.3f}] recence gagne {w}/8", flush=True)
# ---- 20 matchs suivants (dates figees duel4h)
D = pd.read_pickle(L + 'kodo12/duel4_honnete.pkl').reset_index(drop=True)
def x0v4(d, b):
    isD = (d.F == 0).values; rh = b['rh']; toi_r = (d[f'S{rh}_toi'] / d[f'N{rh}']) if rh else d.toi_n
    rl = ((toi_r / d.toi_ly).clip(.6, 1.6) ** b['r']).fillna(1.0); out = 0
    for c in ST:
        h = b['H'][c]; S = d[f'S{h}_{c}'] if h else d['o_' + c]; Nn = d[f'N{h}'] if h else d.k
        k = KAPP[c] * np.where(isD, b['KD'][c], b['K'][c]); bb = d['b_' + c] * (rl if c in ('g', 'a', 'sog', 'hit', 'blk') else 1.0)
        out = out + SC[c] * (k * bb + S) / (k + Nn)
    return out
BSc = ['XV', 'base_fp_h', 'o_fp', 'n', 'F', 'fin', 'onl'] + NEW
D['base_fp_h'] = D.base_fp
def duel(chd):
    Q = Q0.merge(pd.DataFrame({'pid': O.pid, 'season': O.season, 'n': O.n, 'XV': Xof(chd)}), on=['pid', 'season', 'n'])
    pred = np.full(len(D), np.nan); xv = np.full(len(D), np.nan)
    for s in D.season.unique():
        m_ = (D.season == s).values; d = D[m_].copy(); d['XV'] = x0v4(d, chd[min(max(s, 2018), 2025)]).values; xv[m_] = d.XV
        tr = Q[Q.season < s]; mm = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=50)).fit(mk(tr, BSc), tr.r_fp - tr.XV, ridge__sample_weight=tr.m)
        pred[m_] = d.XV + mm.predict(mk(d, BSc))
    return pred, xv
p0, _ = duel(REF); print('controle : REF refait vs strange stocke, ecart max', np.nanmax(np.abs(p0 - D.strange.values)).round(4))
e0 = np.abs(p0 - D.y) * D.m / D.m.mean(); grp = {p: i.values for p, i in D.groupby('pid').groups.items()}; keys = list(grp)
BS2 = [np.concatenate([grp[keys[i]] for i in rng.integers(0, len(keys), len(keys))]) for _ in range(1000)]
print(f"\n20 MATCHS SUIVANTS ({len(D)} projections, saisons {sorted(D.season.unique())})")
for lab, chd in V.items():
    p, xv = duel(chd); e = (np.abs(p - D.y) * D.m / D.m.mean()).values; ef = (np.abs(xv - D.y) * D.m / D.m.mean()).values; d = e - e0.values; dd = [d[i].mean() for i in BS2]
    ss = sorted(D.season.unique()); w = sum(d[D.season.values == s].mean() > 0 for s in ss)
    rows.append(dict(horizon='20 matchs', variante=lab, err=e.mean(), err_formule=ef.mean(), diff=d.mean(), lo=np.percentile(dd, 2.5), hi=np.percentile(dd, 97.5), saisons_recence_gagne=w))
    print(f"  {lab:52s} Strange {e.mean():.4f} (formule {ef.mean():.4f}) diff {d.mean():+.4f} [{np.percentile(dd,2.5):+.4f};{np.percentile(dd,97.5):+.4f}] recence gagne {w}/{len(ss)}", flush=True)
pd.DataFrame(rows).to_csv(OUT + 'resultats.csv', index=False)
