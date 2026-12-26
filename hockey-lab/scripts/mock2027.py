import numpy as np, pandas as pd
P = pd.read_pickle('/home/claude/lab/v7_2027.pkl'); sk = pd.read_pickle('/home/claude/lab/sk.pkl')
nm = sk.groupby('pid')['name'].last(); P['name'] = P.pid.map(nm)
P['v'] = P.v7 * 84                                                     # notre valeur (saison)
P['adp'] = (0.6 * P.fpg1 + 0.4 * P.fpg2.fillna(P.fpg1 * 0.9)) * 84     # ce que « tout le monde » regarde : production récente
gl = pd.read_pickle('/home/claude/lab/gl.pkl'); gl['fp'] = 3 * gl.wins - gl.goalsAgainst + 0.2 * gl.saves + 3 * gl.shutouts + gl.otLosses
GS = gl[gl.season >= 2024].groupby(['season', 'gid']).agg(name=('goalieFullName', 'first'), team=('team', 'last'), tot=('fp', 'sum'), gs=('gamesStarted', 'sum')).reset_index()
GS['t82'] = GS.tot * np.where(GS.season == 2026, 84 / 25.0, 84 / 82)
W = {2026: 1, 2025: .5, 2024: .25}; GS['w'] = GS.season.map(W)
cur = GS[GS.season == 2026]; g = GS[GS.gid.isin(cur[cur.gs >= 5].gid)]
G = g.groupby('gid').apply(lambda d: pd.Series({'name': d.sort_values('season').name.iloc[-1], 'team0': d.sort_values('season').team.iloc[-1], 'v': (d.t82 * d.w).sum() / d.w.sum(),
                                                 'adp': d[d.season == 2026].t82.sum() * 0.6 + d[d.season == 2025].tot.sum() * 84 / 82 * 0.4})).reset_index()
G['pid'] = -G.gid; G['grp'] = 'G'
POOL = pd.concat([P[['pid', 'name', 'team0', 'grp', 'v', 'adp']], G[['pid', 'name', 'team0', 'grp', 'v', 'adp']]], ignore_index=True).dropna(subset=['v', 'adp']).reset_index(drop=True)
NT, R_ = 12, 21; NEED = {'F': 10, 'D': 6, 'G': 2}
def ok(c, g):
    c2 = dict(c); c2[g] += 1
    if c2['G'] > 3 or c2['F'] > 13 or c2['D'] > 9: return False
    return sum(max(c2[k], NEED[k]) for k in NEED) <= R_
def draft(slot, seed):
    rng = np.random.default_rng(seed); n = len(POOL); grp = POOL.grp.values
    o_opp = np.argsort(-(POOL.adp.values * (1 + rng.normal(0, .12, n)))); o_me = np.argsort(-POOL.v.values)
    order = [i for r in range(R_) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
    tk = np.zeros(n, bool); C = [{'F': 0, 'D': 0, 'G': 0} for _ in range(NT)]; mine = []; log = []
    for k, t in enumerate(order):
        src = o_me if t == slot else o_opp
        i = next((j for j in src if not tk[j] and ok(C[t], grp[j])), None)
        if i is None: continue
        tk[i] = True; C[t][grp[i]] += 1; log.append((k + 1, t + 1, i))
        if t == slot: mine.append((k // NT + 1, k + 1, i))
    return mine, log
print('TABLEAU — 30 premiers selon v6 (FP projetés sur la saison) :')
B = POOL.sort_values('v', ascending=False).reset_index(drop=True)
for r in range(30): x = B.iloc[r]; print(f'  {r+1:2d}. {x["name"]:22s} {x.team0} {x.grp} {x.v:5.0f}')
print('\nMeilleurs gardiens :', ', '.join(f'{x["name"]} ({x.team0}) {x.v:.0f}' for _, x in B[B.grp == "G"].head(8).iterrows()))
print('\nMeilleurs défenseurs :', ', '.join(f'{x["name"]} {x.v:.0f}' for _, x in B[B.grp == "D"].head(8).iterrows()))
out = {}
for slot in range(NT):
    mine, log = draft(slot, 2027 + slot); out[slot + 1] = mine
    proj = sum(POOL.v[i] for _, _, i in mine)
    print(f'\nPosition {slot+1:2d} : ' + ' · '.join(f'R{r} {POOL.name[i]} ({POOL.grp[i]})' for r, _, i in mine[:6]) + f'  … gardiens aux rondes {[r for r, _, i in mine if POOL.grp[i] == "G"]}')
import json; json.dump({k: [(r, p, POOL.name[i], POOL.grp[i], POOL.team0[i], round(POOL.v[i])) for r, p, i in v] for k, v in out.items()}, open('/home/claude/lab/mock2027.json', 'w'))
