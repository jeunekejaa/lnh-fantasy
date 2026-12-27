"""Fourchettes de repêchage : distribution empirique du rapport réel ÷ projeté (FP de la saison, blessures comprises).
Projection centrale inchangée : v7 × matchs de l'équipe (patineurs), G4 (gardiens).
Univers : les 300 patineurs les mieux projetés de chaque saison (ceux qui se repêchent) et les gardiens projetés à 60 FP et plus.
Validation chronologique : les quantiles de la saison s viennent seulement des saisons < s. Saisons jugées : 2018-19 à 2025-26.
Variantes : GLOBAL (un seul jeu de quantiles) · RANG (par tranche de rang projeté) · RANG+PROFIL (rang × recrue/âge)."""
import glob, numpy as np, pandas as pd
P = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/avail_parts/*.pkl'))], ignore_index=True)
P['proj'] = P.v7 * P.G; P['act'] = P.gp * P.fpg
P['rk'] = P.groupby('season').proj.rank(ascending=False); P = P[P.rk <= 300].copy()
P['tr'] = pd.cut(P.rk, [0, 15, 30, 60, 100, 300], labels=['1-15', '16-30', '31-60', '61-100', '101-300'])
P['prof'] = np.where(P.sh1.isna(), 'recrue', np.where(P.age >= 32, '32+', np.where(P.age <= 23, '≤23', '24-31')))
P['pos'] = P.grp
Gk = pd.read_pickle('/home/claude/lab/goalie_v6.pkl'); Gk = Gk[Gk.g4 >= 60].copy()
Gk['proj'] = Gk.g4; Gk['act'] = Gk.fp; Gk['tr'] = Gk.grp; Gk['prof'] = Gk.grp; Gk['pos'] = 'G'
P['ratio'] = P.act / P.proj; Gk['ratio'] = Gk.act / Gk.proj
Q = {'P05': .05, 'P10': .10, 'P20': .20, 'P50': .50, 'P80': .80, 'P90': .90, 'P95': .95}
def quantiles(hist, keys):
    if not keys: return {(): hist.ratio.quantile(list(Q.values())).values}
    out = {}
    for k, d in hist.groupby(keys, observed=True):
        k = k if isinstance(k, tuple) else (k,)
        out[k] = d.ratio.quantile(list(Q.values())).values if len(d) >= 40 else None
    out['_all'] = hist.ratio.quantile(list(Q.values())).values
    return out
def apply(te, qs, keys):
    rows = []
    for _, r in te.iterrows():
        k = tuple(r[c] for c in keys) if keys else ()
        q = qs.get(k) if keys else qs[()]
        if q is None: q = qs['_all']
        rows.append(q * r.proj)
    return pd.DataFrame(rows, columns=list(Q), index=te.index)
VAR = {'GLOBAL': [], 'RANG': ['tr'], 'RANG+PROFIL': ['tr', 'prof']}
def run(D, label):
    print(f'\n######## {label} ########')
    res = {}
    for name, keys in VAR.items():
        parts = []
        for s in range(2018, 2026):
            hist = D[D.season < s]; te = D[D.season == s]
            if not len(te): continue
            qs = quantiles(hist, keys); parts.append(pd.concat([te, apply(te, qs, keys)], axis=1))
        R = pd.concat(parts); res[name] = R
        cov = lambda d, lo, hi: ((d.act >= d[lo]) & (d.act <= d[hi])).mean()
        print(f'{name:12s} couverture P20-P80 {cov(R, "P20", "P80"):.1%} (cible 60) · P10-P90 {cov(R, "P10", "P90"):.1%} (80) · P5-P95 {cov(R, "P05", "P95"):.1%} (90) · sous P10 {(R.act < R.P10).mean():.1%} · au-dessus P90 {(R.act > R.P90).mean():.1%} · largeur P10-P90 moyenne {(R.P90 - R.P10).mean():.0f} FP')
    return res
resS = run(P, 'PATINEURS (300 premiers)'); resG = run(Gk, 'GARDIENS')
def detail(R, by, title):
    print(f'\n--- {title} : couverture P10-P90 par {by} ---')
    for k, d in R.groupby(by, observed=True):
        c = ((d.act >= d.P10) & (d.act <= d.P90)).mean(); print(f'  {str(k):10s} n={len(d):4d} · {c:.1%} · sous P10 {(d.act < d.P10).mean():.1%} · au-dessus P90 {(d.act > d.P90).mean():.1%} · P10-P50-P90 moyens {d.P10.mean():.0f}-{d.P50.mean():.0f}-{d.P90.mean():.0f} (proj {d.proj.mean():.0f})')
for v in ('GLOBAL', 'RANG+PROFIL'):
    R = resS[v]; print(f'\n=========== PATINEURS, variante {v} ==========='); detail(R, 'tr', 'rang projeté'); detail(R, 'prof', 'profil'); detail(R, 'pos', 'position'); detail(R, 'season', 'saison')
detail(resG['RANG'], 'tr', 'GARDIENS, groupe (variante par groupe)')
pd.to_pickle({'S': resS, 'G': resG}, '/home/claude/lab/ranges.pkl')
