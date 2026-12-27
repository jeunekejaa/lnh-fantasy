# j3 : evaluation du rejeu LINEQ (lab/jan3/E_audit/lineq_replay.pkl). Erreur quadratique par match (ponderee par les matchs),
# LINEQ (coef 0,1 de l'app) vs sans ; coef appris en chronologique (saisons < s) ; pente par saison ; placebo (lq melange dans la coupe) ;
# IC 95 % bootstrap par joueur ; saisons gagnees. Usage : python3 scripts/j3_lineq_eval.py [fichier]
import numpy as np, pandas as pd, sys
R = pd.read_pickle(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/lab/jan3/E_audit/lineq_replay.pkl')
R = R[R.lq.notna()].reset_index(drop=True)
rng = np.random.default_rng(0)
R['lq_pl'] = R.groupby('cut').lq.transform(lambda s: rng.permutation(s.values))
HZ = {'match suivant': ('y1', None), '7 jours': ('y7', 'n7'), '14 jours': ('y14', 'n14')}
seasons = sorted(R.season.unique()); pids = R.pid.unique(); pix = {p: i for i, p in enumerate(pids)}; R['pi'] = R.pid.map(pix)
def boot(d, w, B=1000):
    s = np.bincount(R.pi, d * w, len(pids)); sw = np.bincount(R.pi, w, len(pids)); out = []
    for _ in range(B):
        ii = rng.integers(0, len(pids), len(pids)); out.append(s[ii].sum() / sw[ii].sum())
    return np.percentile(out, [2.5, 97.5])
lines = []
P = lambda *a: (print(*a), lines.append(' '.join(str(x) for x in a)))
P(f'Situations : {len(R)} (attaquants x coupes hebdomadaires), saisons {seasons[0]}-{seasons[-1]} ; lq != 0 : {(R.lq != 0).mean():.3f} ; |lq| >= 0,3 : {(R.lq.abs() >= .3).mean():.3f}')
for hz, (yc, nc) in HZ.items():
    n = R[nc].values if nc else np.ones(len(R)); ok = n > 0; y = np.where(ok, R[yc].values / np.where(ok, n, 1), np.nan)
    w = np.where(ok, n, 0.0); y = np.nan_to_num(y)
    z = R.base_off.values * R.lq.values; zp = R.base_off.values * R.lq_pl.values; b = R.base.values
    e0 = (y - b) ** 2; e1 = (y - b - 0.1 * z) ** 2; ep = (y - b - 0.1 * zp) ** 2
    d1 = e1 - e0; dp = ep - e0
    P(f'\n=== Cible : FP par match, {hz} (erreur quadratique ; negatif = LINEQ aide) ===')
    m = lambda d, msk=slice(None): (d[msk] * w[msk]).sum() / w[msk].sum()
    ci = boot(d1, w); cip = boot(dp, w)
    wins = sum(m(d1, (R.season == s).values) < 0 for s in seasons)
    P(f'LINEQ coef 0,1 vs sans : {m(d1) * 1000:+.3f} x1e-3 FP^2 [IC {ci[0] * 1000:+.3f} ; {ci[1] * 1000:+.3f}], saisons gagnees {wins}/{len(seasons)} ; '
      f'placebo {m(dp) * 1000:+.3f} [{cip[0] * 1000:+.3f} ; {cip[1] * 1000:+.3f}] ; erreur de base {m(e0):.4f}')
    big = (np.abs(R.lq.values) >= .3)
    P(f'  sous-groupe |lq| >= 0,3 (trio nettement change, {big.mean():.0%}) : {m(d1, big) * 1000:+.3f} x1e-3, saisons gagnees {sum(m(d1, big & (R.season == s).values) < 0 for s in seasons)}/{len(seasons)}')
    # pente par saison (coef optimal dans la saison) et coef appris en chronologique
    row = []
    for s in seasons:
        k = (R.season == s).values; r = y[k] - b[k]
        c_in = (w[k] * z[k] * r).sum() / (w[k] * z[k] ** 2).sum()
        tr = (R.season < s).values
        if tr.any():
            c_ch = (w[tr] * z[tr] * (y[tr] - b[tr])).sum() / (w[tr] * z[tr] ** 2).sum()
            dch = m((y - b - c_ch * z) ** 2 - e0, k)
        else: c_ch, dch = np.nan, np.nan
        # erreur type de la pente (bootstrap rapide par joueur dans la saison)
        pk = R.pid.values[k]; up = np.unique(pk); idx = {p: np.where(pk == p)[0] for p in up}; bs = []
        for _ in range(200):
            ii = np.concatenate([idx[p] for p in rng.choice(up, len(up))]); bs.append((w[k][ii] * z[k][ii] * r[ii]).sum() / (w[k][ii] * z[k][ii] ** 2).sum())
        row.append((s, c_in, np.percentile(bs, 2.5), np.percentile(bs, 97.5), m(d1, k), c_ch, dch))
    P('  saison | pente dans la saison [IC 95 %] | effet coef 0,1 (x1e-3) | coef appris saisons < s | effet de ce coef (x1e-3)')
    for s, c_in, lo, hi, e01, c_ch, dch in row:
        P(f'  {s}   | {c_in:+.3f} [{lo:+.3f} ; {hi:+.3f}] | {e01 * 1000:+.3f} | {c_ch:+.3f} | {dch * 1000:+.3f}')
    ch = [(s, c_ch, dch) for s, _, _, _, _, c_ch, dch in row if np.isfinite(dch)]
    if ch:
        tot = np.mean([x[2] for x in ch]); P(f'  coef chronologique : effet moyen {tot * 1000:+.3f} x1e-3, saisons gagnees {sum(x[2] < 0 for x in ch)}/{len(ch)}')
    rall = y - b; c_all = (w * z * rall).sum() / (w * z ** 2).sum(); P(f'  pente toutes saisons confondues : {c_all:+.3f} (l\'app : +0,10)')
open('/home/claude/lab/jan3/E_audit/lineq_eval.txt', 'w').write('\n'.join(lines) + '\n')
