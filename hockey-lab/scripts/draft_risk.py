"""Valeur décisionnelle des fourchettes : repêchages complets (patineurs v7 + gardiens G4), 2018-19 à 2025-26.
Quantiles (rapport réel ÷ projeté) appris sur les saisons passées seulement : patineurs par rang + profil, gardiens par groupe.
S0 projection · S1 70 % proj + 30 % P10 (plancher) · S2 70 % proj + 30 % P90 (potentiel) · S3 P50 (médiane, blessures comprises)
S4 projection, mais entre joueurs à 3 % près je prends le plus sûr (P10) · S5 idem, le plus haut potentiel (P90)."""
import glob, numpy as np, pandas as pd
P = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/avail_parts/*.pkl'))], ignore_index=True)
P['proj'] = P.v7 * P.G; P['act'] = P.gp * P.fpg; P['rk'] = P.groupby('season').proj.rank(ascending=False)
P['tr'] = pd.cut(P.rk, [0, 15, 30, 60, 100, 300, 9999], labels=['1-15', '16-30', '31-60', '61-100', '101-300', '300+'])
P['prof'] = np.where(P.sh1.isna(), 'recrue', np.where(P.age >= 32, '32+', np.where(P.age <= 23, '≤23', '24-31')))
P['ratio'] = P.act / P.proj
Gk = pd.read_pickle('/home/claude/lab/goalie_v6.pkl'); Gk['proj'] = Gk.g4.clip(lower=5); Gk['act'] = Gk.fp; Gk['ratio'] = Gk.act / Gk.proj
QQ = [.1, .5, .9]
def qtab(hist, keys):
    t = {k if isinstance(k, tuple) else (k,): d.ratio.quantile(QQ).values for k, d in hist.groupby(keys, observed=True) if len(d) >= 40}
    return t, hist.ratio.quantile(QQ).values
def addq(te, hist, keys):
    t, a = qtab(hist, keys); q = np.array([t.get(tuple(r), a) for r in te[keys].itertuples(index=False)])
    te = te.copy(); te['P10'], te['P50'], te['P90'] = (q * te.proj.values[:, None]).T; return te
NT, R_ = 12, 21; NEED = {'F': 10, 'D': 6, 'G': 2}
def ok(c, g):
    c2 = dict(c); c2[g] += 1
    if c2['G'] > 3 or c2['F'] > 13 or c2['D'] > 9: return False
    return sum(max(c2[k], NEED[k]) for k in NEED) <= R_
def lineup(pl):
    F = sorted([t for g, t in pl if g == 'F'], reverse=True); D = sorted([t for g, t in pl if g == 'D'], reverse=True); G = sorted([t for g, t in pl if g == 'G'], reverse=True)
    return sum(F[:10]) + sum(D[:6]) + sum(sorted(F[10:] + D[6:], reverse=True)[:2]) + sum(G[:2]) + 0.3 * sum(G[2:3])
res = []
for s in range(2018, 2026):
    sk = addq(P[P.season == s], P[(P.season < s) & (P.rk <= 300)], ['tr', 'prof'])
    gk = addq(Gk[Gk.season == s], Gk[(Gk.season < s) & (Gk.g4 >= 60)], ['grp'])
    G_ = sk.G.iloc[0]
    B = pd.DataFrame({'grp': list(sk.grp) + ['G'] * len(gk), 'act': list(sk.act) + list(gk.act), 'proj': list(sk.proj) + list(gk.proj),
                      'P10': list(sk.P10) + list(gk.P10), 'P50': list(sk.P50) + list(gk.P50), 'P90': list(sk.P90) + list(gk.P90),
                      'adp': list((0.6 * sk.fpg1.fillna(sk.v7) + 0.4 * sk.fpg2.fillna(sk.fpg1.fillna(sk.v7))) * G_) + list(gk.fp1.fillna(40) * G_ / 82)})
    grp = B.grp.values; act = B.act.values; n = len(B); proj = B.proj.values
    score = {'S0': proj, 'S1': .7 * proj + .3 * B.P10.values, 'S2': .7 * proj + .3 * B.P90.values, 'S3': B.P50.values}
    for slot in range(NT):
        for rep in range(3):
            rng = np.random.default_rng(s * 100 + slot * 3 + rep); o_opp = np.argsort(-(B.adp.values * (1 + rng.normal(0, .12, n))))
            order = [i for r in range(R_) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
            row = {'season': s, 'slot': slot + 1}
            for S in ['S0', 'S1', 'S2', 'S3', 'S4', 'S5']:
                tk = np.zeros(n, bool); C = [{'F': 0, 'D': 0, 'G': 0} for _ in range(NT)]; mine = []
                o_me = np.argsort(-(score[S] if S in score else proj))
                for t in order:
                    if t != slot: i = next((j for j in o_opp if not tk[j] and ok(C[t], grp[j])), None)
                    else:
                        i = next((j for j in o_me if not tk[j] and ok(C[t], grp[j])), None)
                        if S in ('S4', 'S5') and i is not None:          # départage entre joueurs à 3 % près de la meilleure projection
                            cand = [j for j in o_me if not tk[j] and ok(C[t], grp[j]) and proj[j] >= 0.97 * proj[i]][:6]
                            key = B.P10.values if S == 'S4' else B.P90.values
                            i = max(cand, key=lambda j: key[j])
                    if i is None: continue
                    tk[i] = True; C[t][grp[i]] += 1
                    if t == slot: mine.append(i)
                row[S] = lineup([(grp[i], act[i]) for i in mine])
                row['sd_' + S] = np.mean([(B.P90.values[i] - B.P10.values[i]) / max(proj[i], 1) for i in mine])
            res.append(row)
    print(s, 'fait', flush=True)
D = pd.DataFrame(res); LAB = {'S0': 'projection (actuel)', 'S1': '70 % proj + 30 % plancher', 'S2': '70 % proj + 30 % potentiel', 'S3': 'médiane P50', 'S4': 'départage : le plus sûr', 'S5': 'départage : le plus haut potentiel'}
print(f'\n{len(D)} repêchages · FP réels de l\'alignement')
rng = np.random.default_rng(1); ss = D.season.unique()
for S, lab in LAB.items():
    b = [];
    for _ in range(2000):
        x = pd.concat([D[D.season == q] for q in rng.choice(ss, len(ss))]); b.append((x[S] - x.S0).mean())
    b = np.array(b)
    print(f'  {lab:34s} {D[S].mean():6.0f} · écart {D[S].mean() - D.S0.mean():+6.1f} [IC {np.percentile(b, 2.5):+.0f} ; {np.percentile(b, 97.5):+.0f}] · mieux {int((D[S] > D.S0).sum()):3d}/{len(D)} · saisons + {int(D.groupby("season").apply(lambda d: (d[S] - d.S0).mean() > 0).sum())}/8 · largeur relative des fourchettes {D["sd_" + S].mean():.2f} · écart-type du résultat {D[S].std():.0f}')
D.to_pickle('/home/claude/lab/draft_risk.pkl')
