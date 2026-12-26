"""Repêchage simulé : brut (v6) contre « valeur par rapport au prochain disponible » (VONA, v6).
Autres équipes : classement GAF + bruit (σ par match) pour imiter les surprises d'un vrai repêchage ESPN.
VONA : à chacun de mes choix, je prévois les choix des autres jusqu'à mon prochain tour (selon GAF, sans connaître le bruit),
puis je compare, par position, le meilleur disponible maintenant au meilleur qui restera ; je prends la position qui perd le plus à attendre."""
import numpy as np, pandas as pd
exec(open('/home/claude/scripts/draft_sim.py').read().split("def run(")[0])
def draft(pool, slot, mode, noise, seed):
    rng = np.random.default_rng(seed)
    P = pool.reset_index(drop=True); n = len(P); grp = P.grp.values; v6 = P.v6.values; gaf = P.gaf.values; tot = P.tot.values
    opp = gaf + rng.normal(0, noise, n)                   # ce que les autres croient (avec surprises)
    o_opp = np.argsort(-opp); o_gaf = np.argsort(-gaf); o_v6 = np.argsort(-v6)
    order = [i for r in range(NR) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
    taken = np.zeros(n, bool); cnt = [{'F': 0, 'D': 0} for _ in range(NT)]; mine = []
    def ok(c, g):
        f, d = c['F'], c['D']
        return (f < NF + NU and f + 1 + max(d, ND) <= NR) if g == 'F' else (d < ND + NU and d + 1 + max(f, NF) <= NR)
    def first(ordr, tk, c, g=None):
        for i in ordr:
            if not tk[i] and (g is None or grp[i] == g) and ok(c, grp[i]): return i
        return None
    for k, t in enumerate(order):
        c = cnt[t]
        if t != slot: i = first(o_opp, taken, c)
        elif mode == 'brut': i = first(o_v6, taken, c)
        else:
            nxt = next((j for j in range(k + 1, len(order)) if order[j] == slot), None)
            cand = {g: first(o_v6, taken, c, g) for g in ('F', 'D')}; cand = {g: i for g, i in cand.items() if i is not None}
            if nxt is None or len(cand) < 2: i = first(o_v6, taken, c)
            else:
                tk = taken.copy(); cc = [dict(x) for x in cnt]
                for j in range(k + 1, nxt):                 # je prévois les autres avec GAF (sans le bruit)
                    tt = order[j]; ii = first(o_gaf, tk, cc[tt])
                    if ii is not None: tk[ii] = True; cc[tt][grp[ii]] += 1
                loss = {}
                for g, i0 in cand.items():
                    c2 = dict(c); c2[g] += 0
                    tk2 = tk.copy(); tk2[i0] = False
                    later = first(o_v6, tk, c, g)        # meilleur à cette position encore là à mon prochain tour
                    loss[g] = v6[i0] - (v6[later] if later is not None else 0)
                i = cand[max(loss, key=loss.get)]
        if i is None: continue
        taken[i] = True; c[grp[i]] += 1
        if t == slot: mine.append({'grp': grp[i], 'tot': tot[i]})
    return lineup(mine)
res = []
for noise in (0.0, 0.3, 0.6):
    for s in sorted(d0.season.unique()):
        pool = d0[d0.season == s][['pid', 'grp', 'v6', 'gaf', 'tot']]
        for slot in range(NT):
            for rep in range(3 if noise else 1):
                sd = s * 100 + slot * 7 + rep
                res.append((noise, s, slot + 1, draft(pool, slot, 'brut', noise, sd), draft(pool, slot, 'vona', noise, sd)))
    print('bruit', noise, 'fait', flush=True)
R = pd.DataFrame(res, columns=['bruit', 'saison', 'rang', 'brut', 'vona']); R['gain'] = R.vona - R.brut
for nz, x in R.groupby('bruit'):
    print(f'\nAutres équipes avec bruit σ={nz} FP/m : brut {x.brut.mean():.0f} · VONA {x.vona.mean():.0f} · gain {x.gain.mean():+.1f} FP · mieux {int((x.gain>0).sum())}/{len(x)} · pire {int((x.gain<0).sum())}')
    print('   par saison :', x.groupby('saison').gain.mean().round(0).to_dict())
R.to_pickle('/home/claude/lab/draft_vona.pkl')
