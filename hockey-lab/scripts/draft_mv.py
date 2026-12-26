"""Valeur marginale au repêchage. Repêchages complets (patineurs v7.1 + gardiens G5), 2018-19 à 2025-26, 12 positions × 3 tirages.
Les autres équipes : moyenne des FP/match passés + bruit (comme draft_risk). Jugement : FP réels de l'alignement (10 A, 6 D, 2 UT, 2 G),
avec le ballottage : pour chaque position, des joueurs libres « fantômes » valant la production réelle moyenne des 12 meilleurs non repêchés (selon nos projections),
qui peuvent remplacer un choix faible, et les matchs manqués par blessure comblés à 50 % au rythme de ces joueurs libres.
M0 projection brute (actuel) · M1 valeur au-dessus du dernier titulaire de la ligue (12 × besoins) · M2 valeur au-dessus du meilleur joueur libre attendu (12 × besoins + 12)
M3 M2, mais remplaçant des gardiens = joueur libre attendu en tenant compte des 2 gardiens requis + 1 réserviste par équipe."""
import glob, numpy as np, pandas as pd
A = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/avail_parts/*.pkl'))], ignore_index=True)
C = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/strict_c1_parts/*.pkl'))], ignore_index=True)[['season', 'pid', 'v7c']]
A = A.merge(C, on=['season', 'pid'], how='left'); A['v71'] = A.v7c.fillna(A.v7)
print('patineurs avec v7.1 :', A.v7c.notna().mean().round(3))
Gk = pd.read_pickle('/home/claude/lab/goalie_testA.pkl'); Gk['proj'] = Gk['fp_G4-2'].clip(lower=5)
NT, R_ = 12, 21; NEED = {'F': 10, 'D': 6, 'G': 2}
def ok(c, g):
    c2 = dict(c); c2[g] += 1
    if c2['G'] > 3 or c2['F'] > 13 or c2['D'] > 9: return False
    return sum(max(c2[k], NEED[k]) for k in NEED) <= R_
def lineup(pl, rep):
    F = sorted([t for g, t in pl if g == 'F'] + [rep['F']] * 3, reverse=True); D = sorted([t for g, t in pl if g == 'D'] + [rep['D']] * 3, reverse=True)
    G = sorted([t for g, t in pl if g == 'G'] + [rep['G']] * 2, reverse=True)
    return sum(F[:10]) + sum(D[:6]) + sum(sorted(F[10:] + D[6:], reverse=True)[:2]) + sum(G[:2])
res = []
for s in range(2018, 2026):
    sk = A[A.season == s]; gk = Gk[Gk.season == s]; G_ = sk.G.iloc[0]
    B = pd.DataFrame({'grp': list(sk.grp) + ['G'] * len(gk), 'proj': list(sk.v71 * G_) + list(gk.proj),
                      'gp': list(sk.gp) + [np.nan] * len(gk), 'fpg': list(sk.fpg) + [np.nan] * len(gk), 'act': list(sk.gp * sk.fpg) + list(gk.fp),
                      'adp': list((0.6 * sk.fpg1.fillna(sk.v7) + 0.4 * sk.fpg2.fillna(sk.fpg1.fillna(sk.v7))) * G_) + list(gk.fp1.fillna(40) * G_ / 82)})
    grp = B.grp.values; n = len(B); proj = B.proj.values
    def lvl(g, k): return B[B.grp == g].proj.nlargest(k).min()
    r1 = {g: lvl(g, NT * NEED[g]) for g in NEED}; r2 = {g: lvl(g, NT * NEED[g] + NT) for g in NEED}; r3 = dict(r2); r3['G'] = lvl('G', NT * 3 + NT)
    score = {'M0': proj, 'M1': proj - np.vectorize(r1.get)(grp), 'M2': proj - np.vectorize(r2.get)(grp), 'M3': proj - np.vectorize(r3.get)(grp)}
    for slot in range(NT):
        for rep in range(3):
            rng = np.random.default_rng(s * 100 + slot * 3 + rep); o_opp = np.argsort(-(B.adp.values * (1 + rng.normal(0, .12, n))))
            order = [i for r in range(R_) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
            row = {'season': s, 'slot': slot + 1}
            for S, sc in score.items():
                tk = np.zeros(n, bool); Cn = [{'F': 0, 'D': 0, 'G': 0} for _ in range(NT)]; mine = []; o_me = np.argsort(-sc)
                for t in order:
                    i = next((j for j in (o_me if t == slot else o_opp) if not tk[j] and ok(Cn[t], grp[j])), None)
                    if i is None: continue
                    tk[i] = True; Cn[t][grp[i]] += 1
                    if t == slot: mine.append(i)
                fa = B[~tk]; repv = {g: fa[fa.grp == g].nlargest(12, 'proj').act.mean() for g in NEED}
                repg = {g: repv[g] / G_ for g in ('F', 'D')}
                val = [(grp[i], B.act.values[i] + (0.5 * (G_ - B.gp.values[i]) * repg[grp[i]] if grp[i] != 'G' else 0)) for i in mine]
                row[S] = lineup(val, repv); row['nG_' + S] = sum(grp[i] == 'G' for i in mine); row['nD_' + S] = sum(grp[i] == 'D' for i in mine)
                row['g1_' + S] = next(k for k, i in enumerate(mine) if grp[i] == 'G') + 1 if any(grp[i] == 'G' for i in mine) else 99
            res.append(row)
    print(s, {g: round(r2[g]) for g in NEED}, flush=True)
D = pd.DataFrame(res); D.to_pickle('/home/claude/lab/draft_mv.pkl')
LAB = {'M0': 'projection brute (actuel)', 'M1': 'au-dessus du dernier titulaire', 'M2': 'au-dessus du joueur libre attendu', 'M3': 'M2, gardiens avec réserviste'}
rng = np.random.default_rng(1); ss = D.season.unique(); print(f'\n{len(D)} repêchages · FP réels de l\'alignement (ballottage compris)')
for S, lab in LAB.items():
    b = np.array([pd.concat([D[D.season == q] for q in rng.choice(ss, len(ss))]).pipe(lambda x: (x[S] - x.M0).mean()) for _ in range(2000)])
    print(f'  {lab:36s} {D[S].mean():6.0f} · écart {D[S].mean() - D.M0.mean():+6.1f} [IC {np.percentile(b, 2.5):+.0f} ; {np.percentile(b, 97.5):+.0f}] · mieux {int((D[S] > D.M0).sum()):3d}/{len(D)} · saisons + {int(D.groupby("season").apply(lambda d: (d[S] - d.M0).mean() > 0).sum())}/8 · gardiens {D["nG_"+S].mean():.1f} (1er au tour {D["g1_"+S].median():.0f}) · déf. {D["nD_"+S].mean():.1f}')
