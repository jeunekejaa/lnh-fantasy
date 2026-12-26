"""Repêchage simulé complet : 10 A + 6 D + 2 utilité + 2 G + 1 banc = 21 joueurs, 3 gardiens maximum.
Valeurs en FP de saison. Patineurs : FP/match × 82. Gardiens : FP de saison.
Gardiens « maison » : FP des 3 saisons passées (1 ; 0,5 ; 0,25), ramenés à 82 matchs d'équipe.
Autres équipes : GAF (+ bruit). Moi : selon v6 + gardiens maison, avec plusieurs façons de gérer les gardiens.
Jugement : FP réels — 10 A + 6 D + 2 utilité + les 2 meilleurs gardiens (+ 30 % du 3e, qui joue quand un partant est au repos)."""
import numpy as np, pandas as pd, csv, re, unicodedata
exec(open('/home/claude/scripts/draft_sim.py').read().split("NT, NF")[0])
def key(n):
    n = unicodedata.normalize('NFD', str(n)).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', re.sub(r'\(.*?\)', '', n))
def gload(path, scaled):
    rows = list(csv.reader(open(path, encoding='utf-8-sig'))); hi = next(i for i, r in enumerate(rows) if 'PLAYER' in r and 'GP' in r); h = rows[hi]; w = rows[hi - 1]; out = {}
    for r in rows[hi + 1:]:
        d = dict(zip(h, r))
        if d.get('POS') != 'G' or not d.get('PLAYER'): continue
        f = lambda c: (float(d.get(c) or 0) / (float(w[h.index(c)]) if scaled and float(w[h.index(c)] or 0) else 1))
        try: out[key(d['PLAYER'])] = 3 * f('W') - f('GA') + 0.2 * f('SV') + 3 * f('SO') + f('OTL')
        except (ValueError, ZeroDivisionError): pass
    return out
GG = {2021: gload('/home/claude/lab/gaf/gaf2122.csv', True)}
for y in (2022, 2023, 2024, 2025): GG[y] = gload(f'/home/claude/lab/gaf/gaf{y % 100:02d}{(y + 1) % 100:02d}.csv', False)
gl = pd.read_pickle('/home/claude/lab/gl.pkl')
gl['fp'] = 3 * gl.wins - gl.goalsAgainst + 0.2 * gl.saves + 3 * gl.shutouts + gl.otLosses
GS = gl.groupby(['season', 'gid']).agg(name=('goalieFullName', 'first'), tot=('fp', 'sum'), gs=('gamesStarted', 'sum')).reset_index()
TGN = {2019: 70, 2020: 56, 2012: 48}
GS['tot82'] = GS.tot * 82 / GS.season.map(lambda s: TGN.get(s, 82))
rows = []
for s in range(2021, 2026):
    cur = GS[(GS.season == s) & (GS.gs >= 10)]
    for _, r in cur.iterrows():
        h = GS[(GS.gid == r.gid) & GS.season.between(s - 3, s - 1)]
        w = h.season.map(lambda y: {1: 1, 2: .5, 3: .25}[s - y]); proj = (h.tot82 * w).sum() / w.sum() if len(h) else 60.0
        rows.append(dict(season=s, pid=-int(r.gid), grp='G', v=proj, gafv=GG[s].get(key(r['name']), np.nan), tot=r.tot, name=r['name']))
GP = pd.DataFrame(rows); GP['gafv'] = GP.gafv.fillna(GP.v * 0.8)
print('gardiens par saison :', GP.groupby('season').size().to_dict())
print('précision des projections de gardiens (erreur moyenne en FP de saison) : maison', round((GP.v - GP.tot).abs().mean(), 1), '· GAF', round((GP.gafv - GP.tot).abs().mean(), 1),
      '· corrélation maison', round(GP.v.corr(GP.tot), 3), '· GAF', round(GP.gafv.corr(GP.tot), 3))
SK = d0[['season', 'pid', 'grp', 'v6', 'gaf', 'tot']].copy(); SK['v'] = SK.v6 * 82; SK['gafv'] = SK.gaf * 82
POOL = pd.concat([SK[['season', 'pid', 'grp', 'v', 'gafv', 'tot']], GP[['season', 'pid', 'grp', 'v', 'gafv', 'tot']]], ignore_index=True)
NT = 12; R_ = 21; NEED = {'F': 10, 'D': 6, 'G': 2}; MAXG = 3
def ok(c, g):
    c2 = dict(c); c2[g] += 1
    if g == 'G' and c2['G'] > MAXG: return False
    if g == 'F' and c2['F'] > 13: return False
    if g == 'D' and c2['D'] > 9: return False
    return sum(max(c2[k], NEED[k]) for k in NEED) <= R_
def lineup(pl):
    F = sorted([t for g, t in pl if g == 'F'], reverse=True); D = sorted([t for g, t in pl if g == 'D'], reverse=True); G = sorted([t for g, t in pl if g == 'G'], reverse=True)
    return sum(F[:10]) + sum(D[:6]) + sum(sorted(F[10:] + D[6:], reverse=True)[:2]) + sum(G[:2]) + 0.3 * sum(G[2:3])
def draft(P, slot, strat, noise, seed):
    rng = np.random.default_rng(seed); n = len(P); grp = P.grp.values; v = P.v.values; tot = P.tot.values
    opp = P.gafv.values * (1 + rng.normal(0, noise, n)); o_opp = np.argsort(-opp); o_me = np.argsort(-v)
    order = [i for r in range(R_) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
    tk = np.zeros(n, bool); C = [{'F': 0, 'D': 0, 'G': 0} for _ in range(NT)]; mine = []; rnd = 0
    for k, t in enumerate(order):
        c = C[t]; rnd = k // NT + 1; i = None
        if t != slot: src = o_opp; allow = lambda g: True
        else:
            src = o_me
            if strat == 'attendre':  allow = lambda g: g != 'G' or rnd >= 9 or (R_ - rnd + 1) <= NEED['G'] - c['G'] + 0
            elif strat == 'tot':     allow = lambda g: (g == 'G') if c['G'] < 2 and rnd >= 2 and rnd <= 4 and (rnd >= 3 or c['G'] == 0) else True
            elif strat == '2G':      allow = lambda g: g != 'G' or c['G'] < 2
            else:                    allow = lambda g: True
        for j in src:
            if not tk[j] and allow(grp[j]) and ok(c, grp[j]): i = j; break
        if i is None:
            for j in src:
                if not tk[j] and ok(c, grp[j]): i = j; break
        if i is None: continue
        tk[i] = True; c[grp[i]] += 1
        if t == slot: mine.append((grp[i], tot[i]))
    return lineup(mine), sum(1 for g, _ in mine if g == 'G'), [k for k, (g, _) in enumerate(mine) if g == 'G']
res = []; STR = {'brut': 'brut (meilleur selon le modèle)', 'attendre': 'attendre (aucun gardien avant la 9e ronde)', 'tot': 'tôt (2 gardiens aux rondes 2 à 4)', '2G': 'brut, 2 gardiens max'}
for s in range(2021, 2026):
    P = POOL[POOL.season == s].reset_index(drop=True)
    for slot in range(NT):
        for rep in range(4):
            sd = s * 1000 + slot * 10 + rep
            out = {k: draft(P, slot, k, 0.12, sd) for k in STR}
            res.append(dict(season=s, slot=slot + 1, **{k: o[0] for k, o in out.items()}, **{'nG_' + k: o[1] for k, o in out.items()}, **{'rG_' + k: (o[2][0] + 1 if o[2] else None) for k, o in out.items()}))
    print(s, 'fait', flush=True)
R = pd.DataFrame(res)
print('\nFP réels de mon alignement (moyenne sur 240 repêchages) :')
for k, lab in STR.items(): print(f'  {lab:44s} {R[k].mean():7.0f} · écart vs brut {R[k].mean() - R.brut.mean():+6.0f} · mieux que brut {int((R[k] > R.brut).sum())}/{len(R)} · 1er gardien en moyenne à la ronde {R["rG_" + k].mean():.1f}')
print('\nPar saison (écart vs brut) :'); print(R.groupby('season')[list(STR)].mean().sub(R.groupby('season').brut.mean(), axis=0).round(0).to_string())
GP.to_pickle('/home/claude/lab/goalie_proj.pkl'); R.to_pickle('/home/claude/lab/draft_g.pkl')
