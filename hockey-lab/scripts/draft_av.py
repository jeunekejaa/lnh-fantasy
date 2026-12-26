"""Matchs joués : précision des modèles (B1-B3) puis repêchages simulés avec remplacement (patineurs), 2016-17 à 2025-26.
Les absences se remplacent par des joueurs libres (les meilleurs non repêchés selon v7, à leur production réelle).
A = v7 × matchs de l'équipe · B = v7 × matchs prévus · C = matchs prévus × v7 + matchs manqués × remplaçant prévu."""
import glob, numpy as np, pandas as pd
P = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/avail_parts/*.pkl'))], ignore_index=True)
P['share'] = P['share'].clip(0, 1)
print('=== Précision : part des matchs joués (erreur moyenne absolue) ===')
P['naif'] = P['sh_avg'].fillna(P['share'].mean())
for c in ['naif', 'APP', 'B1', 'B2', 'B3']:
    e = (P[c] - P.share).abs(); h = P.sh1.notna()
    print(f'  {c:5s} tous {e.mean():.4f} · avec historique {e[h].mean():.4f} · sans historique {e[~h].mean():.4f} · biais {(P[c] - P.share).mean():+.3f}')
for a, b in [('B2', 'B1'), ('B3', 'B2'), ('B3', 'naif')]:
    w = P.groupby('season').apply(lambda d: (d[a] - d.share).abs().mean() < (d[b] - d.share).abs().mean()); print(f'  {a} bat {b} : {int(w.sum())}/{len(w)} saisons')

NT, NF, ND, NU, NR = 12, 10, 6, 2, 18
def can(c, g):
    f, d = c['F'], c['D']
    return (f < NF + NU and f + 1 + max(d, ND) <= NR) if g == 'F' else (d < ND + NU and d + 1 + max(f, NF) <= NR)
def run(pool, slot, key, seed, rec):
    rng = np.random.default_rng(seed); n = len(pool); grp = pool.grp.values
    adp = (0.6 * pool.fpg1.fillna(pool.v7) + 0.4 * pool.fpg2.fillna(pool.fpg1.fillna(pool.v7))).values * (1 + rng.normal(0, .12, n))
    o_opp = np.argsort(-adp); o_me = np.argsort(-pool[key].values)
    order = [i for r in range(NR) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
    tk = np.zeros(n, bool); C = [{'F': 0, 'D': 0} for _ in range(NT)]; mine = []
    for t in order:
        src = o_me if t == slot else o_opp
        i = next((j for j in src if not tk[j] and can(C[t], grp[j])), None)
        if i is None: continue
        tk[i] = True; C[t][grp[i]] += 1
        if t == slot: mine.append(i)
    # remplaçant réel : moyenne des 15 meilleurs joueurs libres (selon v7) à la position, à leur production réelle
    rep = {g: pool[(~tk) & (grp == g)].nlargest(15, 'v7').fpg.mean() for g in ('F', 'D')}
    G = pool.G.values[0]; val = []; lost = 0
    for i in mine:
        gp, f = pool.gp.values[i], pool.fpg.values[i]
        val.append((grp[i], gp * f + rec * (G - gp) * rep[grp[i]])); lost += (G - gp) * max(f - rep[grp[i]], 0)
    F_ = sorted([v for g, v in val if g == 'F'], reverse=True); D_ = sorted([v for g, v in val if g == 'D'], reverse=True)
    tot = sum(F_[:NF]) + sum(D_[:ND]) + sum(sorted(F_[NF:] + D_[ND:], reverse=True)[:NU])
    return tot, sum(G - pool.gp.values[i] for i in mine), lost
res = []
for s in sorted(P.season.unique()):
    pool = P[P.season == s].reset_index(drop=True); G = pool.G.iloc[0]
    rp = {g: pool[pool.grp == g].v7.nlargest(NT * (NF + 2 if g == 'F' else ND + 1) + 15).min() for g in ('F', 'D')}
    pool['A'] = pool.v7 * G; pool['B'] = pool.v7 * pool.B3 * G
    pool['C'] = G * (pool.B3 * pool.v7 + (1 - pool.B3) * pool.grp.map(rp))
    for slot in range(NT):
        for rep_i in range(3):
            sd = s * 100 + slot * 3 + rep_i
            for rec in (1.0, 0.5):
                r = {k: run(pool, slot, k, sd, rec) for k in 'ABC'}
                res.append(dict(season=s, slot=slot + 1, rec=rec, **{k: v[0] for k, v in r.items()}, **{'miss_' + k: v[1] for k, v in r.items()}, **{'lost_' + k: v[2] for k, v in r.items()}))
    print(s, 'fait', flush=True)
R = pd.DataFrame(res)
for rec, x in R.groupby('rec'):
    print(f'\n=== Remplacement à {int(rec * 100)} % (les matchs manqués comblés à {int(rec * 100)} % par un joueur libre) — {len(x)} repêchages ===')
    for k, lab in (('A', 'A : v7 × matchs'), ('B', 'B : v7 × matchs prévus'), ('C', 'C : disponibilité fantasy')):
        print(f'  {lab:28s} FP réels {x[k].mean():7.0f} · écart vs A {x[k].mean() - x.A.mean():+6.1f} · mieux que A {int((x[k] > x.A).sum())}/{len(x)} · pire {int((x[k] < x.A).sum())} · matchs manqués {x["miss_" + k].mean():5.0f} · FP perdus aux absences {x["lost_" + k].mean():5.0f}')
    print('  par saison (C − A) :', x.groupby('season').apply(lambda d: round((d.C - d.A).mean())).to_dict())
    print('  par saison (B − A) :', x.groupby('season').apply(lambda d: round((d.B - d.A).mean())).to_dict())
R.to_pickle('/home/claude/lab/draft_av.pkl'); P.to_pickle('/home/claude/lab/avail_all.pkl')
