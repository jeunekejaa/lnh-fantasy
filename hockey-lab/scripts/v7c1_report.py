import glob, numpy as np, pandas as pd
A = pd.read_pickle('/home/claude/lab/strict_all.pkl')[['season', 'pid', 'v7']]
B = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/strict_c1_parts/*.pkl'))], ignore_index=True)
R = B.merge(A, on=['season', 'pid']); print('joueurs-saisons appariés :', len(R), '(référence', len(A), ')')
R['rec'] = R.gp1.isna() & R.gp2.isna()
VS = [('v7', 'v7 actuel'), ('v7c', 'v7 + C1')]
mae = lambda d, v: np.average((d[v] - d.fpg).abs(), weights=d.gp)
rmse = lambda d, v: np.sqrt(np.average((d[v] - d.fpg) ** 2, weights=d.gp))
GR = [('recrues', R[R.rec]), ('recrues ≤ 21 ans', R[R.rec & (R.age <= 21)]), ('recrues ≥ 22 ans', R[R.rec & (R.age >= 22)]), ('établis', R[~R.rec]), ('tous', R)]
print(f'\n{"groupe":20s} {"n":>5s} | {"MAE":>15s} | {"RMSE":>15s} | {"corr":>13s} | {"biais":>13s} | saisons gagnées (MAE)')
for lab, d in GR:
    w = int(d.groupby('season').apply(lambda x: mae(x, 'v7c') < mae(x, 'v7')).sum()); ns = d.season.nunique()
    print(f'{lab:20s} {len(d):5d} | {mae(d, "v7"):.4f} → {mae(d, "v7c"):.4f} | {rmse(d, "v7"):.4f} → {rmse(d, "v7c"):.4f} | {d.v7.corr(d.fpg):.3f} → {d.v7c.corr(d.fpg):.3f} | {np.average(d.v7 - d.fpg, weights=d.gp):+.3f} → {np.average(d.v7c - d.fpg, weights=d.gp):+.3f} | {w}/{ns}')
print('\nPar saison (MAE v7 → v7+C1) — recrues · tous :')
for s, d in R.groupby('season'):
    r = d[d.rec]; print(f'  {s}-{(s + 1) % 100:02d} recrues {mae(r, "v7"):.4f} → {mae(r, "v7c"):.4f} (n={len(r)}) · tous {mae(d, "v7"):.4f} → {mae(d, "v7c"):.4f}')
rng = np.random.default_rng(0)
for lab, d in GR:
    by = d.groupby('season').apply(lambda x: mae(x, 'v7c') - mae(x, 'v7')); bb = np.array([by.values[rng.integers(0, len(by), len(by))].mean() for _ in range(5000)])
    byp = {p: g.index.values for p, g in d.reset_index(drop=True).groupby('pid')}; dd = d.reset_index(drop=True); pids = np.array(list(byp))
    e7 = ((dd.v7 - dd.fpg).abs() * dd.gp).values; ec = ((dd.v7c - dd.fpg).abs() * dd.gp).values; W = dd.gp.values; pb = []
    for _ in range(1000):
        ii = np.concatenate([byp[p] for p in rng.choice(pids, len(pids))]); pb.append((ec[ii].sum() - e7[ii].sum()) / W[ii].sum())
    pb = np.array(pb)
    print(f'  {lab:18s} écart {by.mean():+.4f} · IC95 par saison {np.percentile(bb, [2.5, 97.5]).round(4)} · par joueur {np.percentile(pb, [2.5, 97.5]).round(4)} · P(meilleur) {(pb < 0).mean():.3f}')
print('\nRepêchage (classement) :')
for v, lab in VS:
    print(f'  {lab:10s} corr. de rang {R.groupby("season").apply(lambda d: d[v].rank().corr(d.fpg.rank())).mean():.4f} · FP/m réels des 15 premiers {R.groupby("season").apply(lambda d: d.nlargest(15, v).fpg.mean()).mean():.3f} · des 150 premiers {R.groupby("season").apply(lambda d: d.nlargest(150, v).fpg.mean()).mean():.4f} · recrues dans les 150 premiers : {R.groupby("season").apply(lambda d: d.nlargest(150, v).rec.sum()).mean():.1f}')
# repêchages simulés (patineurs) : 10 saisons × 12 positions × 3
NT, NF, ND, NU, NR = 12, 10, 6, 2, 18
def can(c, g):
    f, d = c['F'], c['D']; return (f < NF + NU and f + 1 + max(d, ND) <= NR) if g == 'F' else (d < ND + NU and d + 1 + max(f, NF) <= NR)
def lineup(pl):
    F = sorted([t for g, t in pl if g == 'F'], reverse=True); D = sorted([t for g, t in pl if g == 'D'], reverse=True)
    return sum(F[:NF]) + sum(D[:ND]) + sum(sorted(F[NF:] + D[ND:], reverse=True)[:NU])
res = []
for s, P in R.groupby('season'):
    P = P.reset_index(drop=True); grp = P.grp.values; tot = (P.gp * P.fpg).values; n = len(P)
    adp = (P.fpg1.fillna(P.v7)).values
    for slot in range(NT):
        for rep in range(3):
            rng2 = np.random.default_rng(s * 100 + slot * 3 + rep); o_opp = np.argsort(-(adp * (1 + rng2.normal(0, .12, n)))); row = {'season': s}
            for v, _ in VS:
                o_me = np.argsort(-P[v].values); tk = np.zeros(n, bool); C = [{'F': 0, 'D': 0} for _ in range(NT)]; mine = []
                for t in [i for r in range(NR) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]:
                    i = next((j for j in (o_me if t == slot else o_opp) if not tk[j] and can(C[t], grp[j])), None)
                    if i is None: continue
                    tk[i] = True; C[t][grp[i]] += 1
                    if t == slot: mine.append((grp[i], tot[i]))
                row[v] = lineup(mine)
            res.append(row)
Dd = pd.DataFrame(res); by = Dd.groupby('season').apply(lambda d: (d.v7c - d.v7).mean())
bb = np.array([by.values[rng.integers(0, len(by), len(by))].mean() for _ in range(5000)])
print(f'  repêchages simulés ({len(Dd)}) : v7 {Dd.v7.mean():.0f} · v7+C1 {Dd.v7c.mean():.0f} · écart {by.mean():+.1f} FP · IC95 par saison {np.percentile(bb, [2.5, 97.5]).round(1)} · saisons + {int((by > 0).sum())}/10 · repêchages mieux {int((Dd.v7c > Dd.v7).sum())}/{len(Dd)}, pire {int((Dd.v7c < Dd.v7).sum())}')
