"""Repêchage simulé (patineurs seulement), 2021-22 à 2025-26.
Les 11 autres équipes choisissent selon GAF (proxy du classement ESPN), en respectant 10 A + 6 D + 2 utilité.
Mon équipe, à chacune des 12 positions de repêchage, choisit soit par FP/match de v6 (« brut »), soit par VORP de v6.
Jugement : FP réels de la saison de mon meilleur alignement (10 A, 6 D, 2 utilité) parmi mes 18 joueurs."""
import numpy as np, pandas as pd, sys
sys.path.insert(0, '/home/claude/scripts')
O = pd.read_pickle('/home/claude/lab/ab6.pkl'); d0 = O[O.n == 0].copy()
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4)
for t in ['v6', 'gaf']: d0[t] = sum(SC[c] * d0[t + '_' + c] for c in SC)
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); T = sk.groupby(['season', 'pid']).agg(tot=('fp', 'sum')).reset_index()
d0 = d0.merge(T, on=['season', 'pid'])
NT, NF, ND, NU, NR = 12, 10, 6, 2, 18
def can(team, g):
    f, d = team['F'], team['D']
    if g == 'F': return f < NF + NU and (f + 1) + max(d, ND) <= NR
    return d < ND + NU and (d + 1) + max(f, NF) <= NR
def lineup(players):
    F = sorted([p['tot'] for p in players if p['grp'] == 'F'], reverse=True); D = sorted([p['tot'] for p in players if p['grp'] == 'D'], reverse=True)
    return sum(F[:NF]) + sum(D[:ND]) + sum(sorted(F[NF:] + D[ND:], reverse=True)[:NU])
def run(pool, slot, key):
    pool = pool.copy(); taken = set(); teams = [{'F': 0, 'D': 0, 'pl': []} for _ in range(NT)]
    order = [i for r in range(NR) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
    byg = pool.sort_values('gaf', ascending=False); bym = pool.sort_values(key, ascending=False)
    for t in order:
        tm = teams[t]; src = bym if t == slot else byg
        for _, p in src.iterrows():
            if p.pid in taken or not can(tm, p.grp): continue
            taken.add(p.pid); tm[p.grp] += 1; tm['pl'].append(p); break
    return lineup(teams[slot]['pl'])
res = []
for s in sorted(d0.season.unique()):
    pool = d0[d0.season == s][['pid', 'grp', 'v6', 'gaf', 'tot']].copy()
    # remplaçant : valeur v6 du (12 × titulaires)e meilleur à sa position (un peu d'utilité comptée chez les A)
    rF = pool[pool.grp == 'F'].v6.nlargest(NT * (NF + 1)).min(); rD = pool[pool.grp == 'D'].v6.nlargest(NT * (ND + 1)).min()
    pool['vorp'] = pool.v6 - np.where(pool.grp == 'F', rF, rD)
    for slot in range(NT):
        res.append((s, slot + 1, run(pool, slot, 'v6'), run(pool, slot, 'vorp')))
    print(s, f'remplaçant A {rF:.2f} · D {rD:.2f}', flush=True)
R = pd.DataFrame(res, columns=['saison', 'rang', 'brut', 'vorp']); R['gain'] = R.vorp - R.brut
print(R.groupby('saison')[['brut', 'vorp', 'gain']].mean().round(0).to_string())
print('\nGain moyen du VORP (FP réels sur la saison) :', round(R.gain.mean(), 1), '· mieux dans', int((R.gain > 0).sum()), '/', len(R), 'repêchages · pire dans', int((R.gain < 0).sum()))
print(R.groupby('rang').gain.mean().round(0).to_dict())
R.to_pickle('/home/claude/lab/draft_sim.pkl')
