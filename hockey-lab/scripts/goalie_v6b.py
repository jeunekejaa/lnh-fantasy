import numpy as np, pandas as pd, glob
R = pd.read_pickle('/home/claude/lab/goalie_v6.pkl')
# G4 : répartition dans les deux sens — les gardiens d'une équipe se partagent ~97 % de ses matchs (le reste : rappels non prévus)
tot = R.groupby(['season', 'team']).st2.transform('sum'); R['st4'] = (R.st2 * (R.G * 0.97 / tot)).clip(0, R.G); R['g4'] = R.st4 * R.fps_p
for k, lab in (('st3', 'G3'), ('st4', 'G4 (deux sens)')): print(f'départs {lab:15s} {(R[k] - R.gs).abs().mean():5.2f} · ' + ' · '.join(f'{g[:12]} {(d[k] - d.gs).abs().mean():5.2f}' for g, d in R.groupby('grp')))
for k in ('g0', 'g3', 'g4'): print(f'FP {k}: {(R[k] - R.fp).abs().mean():6.1f} · corr {R[k].corr(R.fp):.3f} · bat G3 {int(R.groupby("season").apply(lambda d: (d[k]-d.fp).abs().mean() < (d.g3-d.fp).abs().mean()).sum())}/10')
print(R[R.name.isin(['Alexandar Georgiev'])][['season', 'team', 'st2', 'st3', 'st4', 'gs']].round(0).to_string())
# ---- repêchage simulé complet (patineurs v7 + gardiens), autres équipes : production récente
P = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/avail_parts/*.pkl'))], ignore_index=True)
NT, R_ = 12, 21; NEED = {'F': 10, 'D': 6, 'G': 2}
def ok(c, g):
    c2 = dict(c); c2[g] += 1
    if c2['G'] > 3 or c2['F'] > 13 or c2['D'] > 9: return False
    return sum(max(c2[k], NEED[k]) for k in NEED) <= R_
def lineup(pl):
    F = sorted([t for g, t in pl if g == 'F'], reverse=True); D = sorted([t for g, t in pl if g == 'D'], reverse=True); G = sorted([t for g, t in pl if g == 'G'], reverse=True)
    return sum(F[:10]) + sum(D[:6]) + sum(sorted(F[10:] + D[6:], reverse=True)[:2]) + sum(G[:2]) + 0.3 * sum(G[2:3])
res = []
for s in range(2016, 2026):
    sk = P[P.season == s]; G_ = sk.G.iloc[0]; gk = R[R.season == s]
    base = pd.DataFrame({'grp': list(sk.grp) + ['G'] * len(gk), 'tot': list(sk.gp * sk.fpg) + list(gk.fp),
                         'adp': list((0.6 * sk.fpg1.fillna(sk.v7) + 0.4 * sk.fpg2.fillna(sk.fpg1.fillna(sk.v7))) * G_) + list(gk.fp1.fillna(40) * G_ / 82),
                         'sk': list(sk.v7 * G_) + [np.nan] * len(gk)})
    vals = {k: base.sk.fillna(pd.Series([np.nan] * len(sk) + list(gk[k]))).values for k in ('g0', 'g3', 'g4')}
    grp = base.grp.values; tot = base.tot.values; n = len(base)
    for slot in range(NT):
        for rep in range(3):
            rng = np.random.default_rng(s * 100 + slot * 3 + rep); o_opp = np.argsort(-(base.adp.values * (1 + rng.normal(0, .12, n))))
            row = {'season': s}
            for k, v in vals.items():
                o_me = np.argsort(-v); tk = np.zeros(n, bool); C = [{'F': 0, 'D': 0, 'G': 0} for _ in range(NT)]; mine = []
                order = [i for r in range(R_) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
                for t in order:
                    src = o_me if t == slot else o_opp
                    i = next((j for j in src if not tk[j] and ok(C[t], grp[j])), None)
                    if i is None: continue
                    tk[i] = True; C[t][grp[i]] += 1
                    if t == slot: mine.append((grp[i], tot[i]))
                row[k] = lineup(mine); row['G_' + k] = sum(t for g, t in mine if g == 'G')
            res.append(row)
D = pd.DataFrame(res)
print(f'\nRepêchages simulés : {len(D)}')
for k in ('g0', 'g3', 'g4'): print(f'  {k} : FP réels {D[k].mean():7.0f} · écart vs G0 {D[k].mean() - D.g0.mean():+6.1f} · mieux {int((D[k] > D.g0).sum())}/{len(D)} · FP de mes gardiens {D["G_" + k].mean():5.0f}')
print('  par saison (G3 − G0) :', D.groupby('season').apply(lambda d: round((d.g3 - d.g0).mean())).to_dict())
R.to_pickle('/home/claude/lab/goalie_v6.pkl'); D.to_pickle('/home/claude/lab/draft_goalie_v6.pkl')
