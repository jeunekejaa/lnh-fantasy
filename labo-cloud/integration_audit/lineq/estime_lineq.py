"""Estimation de l'effet du retrait de LINEQ (compagnons de trio) sur les projections, données du labo 2026-27 (600 matchs, jusqu'au 22 déc.).
Règle de lineQuality_ (App.gs) reproduite : par match, compagnons = coéquipiers (gardiens exclus) avec le plus de secondes ensemble
(toutes situations : APPROXIMATION, l'app lit ses présences « APP Glace »), on garde les 2 premiers attaquants à 5 MJ+ ;
« FP d'attaque/match » de la saison (3 B + 2 P + 0,5 PPP + 0,5 SHP + 0,2 tirs) ; lq = dernier match / moyenne − 1, borné ±1, 3 matchs+.
Effet sur model (FP/match) : Δ = 0,1 × lq × FP d'attaque projetés (proxy : FP d'attaque/match de la saison) — exact quand f0 > 0
(la correction de tendance f = (f0 + b)/f0 ajoute b aux deux versions)."""
import gzip, json, os, numpy as np
R = '/home/claude/lab/nhl_raw/2026/'; B = '/home/claude/lab/nhl_box/2026/'
ts = lambda s: int(s.split(':')[0]) * 60 + int(s.split(':')[1])
games = sorted(f for f in os.listdir(R) if f.endswith('.json.gz'))
stat = {}; pos = {}; mates_by_game = []
for f in games:
    b = json.load(gzip.open(B + f)); gid = b['id']
    for side in ('homeTeam', 'awayTeam'):
        st = b['playerByGameStats'][side]
        for grp in ('forwards', 'defense'):
            for p in st.get(grp, []):
                if ts(p.get('toi', '0:00')) <= 0: continue
                pos[p['playerId']] = 'F' if grp == 'forwards' else 'D'
                s = stat.setdefault(p['playerId'], [0, 0, 0, 0, 0, 0]); s[0] += 1
                s[1] += p.get('goals', 0); s[2] += p.get('assists', 0); s[3] += p.get('powerPlayPoints', 0) or 0; s[4] += p.get('shorthandedPoints', 0) or 0; s[5] += p.get('sog', 0)
        for p in st.get('goalies', []): pos[p['playerId']] = 'G'
    sh = json.load(gzip.open(R + f))['shifts']; occ = {}
    for x in sh:
        if not x.get('duration') or pos.get(x['playerId']) in (None, 'G'): continue
        a = (x['period'] - 1) * 1200 + ts(x['startTime']); e = (x['period'] - 1) * 1200 + ts(x['endTime'])
        if e > a: occ.setdefault(x['teamAbbrev'], {}).setdefault(x['playerId'], []).append((a, e))
    for t, P in occ.items():
        T = max(e for L in P.values() for _, e in L) + 1; ids = list(P); M = np.zeros((len(ids), T), bool)
        for i, pid in enumerate(ids):
            for a, e in P[pid]: M[i, a:e] = True
        O = M.astype(np.int32) @ M.T.astype(np.int32)
        for i, pid in enumerate(ids):
            if pos.get(pid) != 'F': continue
            o = [(O[i, j], ids[j]) for j in range(len(ids)) if j != i]; o.sort(key=lambda z: -z[0])
            mates_by_game.append((gid, pid, [m for _, m in o[:3]]))
off = {p: (3 * s[1] + 2 * s[2] + .5 * s[3] + .5 * s[4] + .2 * s[5]) / s[0] for p, s in stat.items() if pos.get(p) == 'F' and s[0] >= 5}
hist = {}
for gid, pid, ms in sorted(mates_by_game):
    if pid not in off: continue
    mm = [m for m in ms if m in off][:2]
    if len(mm) == 2: hist.setdefault(pid, []).append((off[mm[0]] + off[mm[1]]) / 2)
lq = {}
for pid, h in hist.items():
    if len(h) < 3: continue
    avg = sum(h) / len(h)
    if avg > 0: lq[pid] = round(max(-1, min(1, h[-1] / avg - 1)), 2)
D = {p: .1 * v * off[p] for p, v in lq.items() if v != 0}
a = np.abs(np.array(list(D.values())))
print(f'attaquants avec lq : {len(lq)} ; touchés (lq ≠ 0) : {len(D)} ; |Δ FP/match| max {a.max():.3f}, moyen {a.mean():.3f}, médian {np.median(a):.3f} ; '
      f'Δ > 0,10 : {(a > .1).sum()} ; signe : {sum(1 for v in D.values() if v > 0)} montent si on gardait LINEQ / {sum(1 for v in D.values() if v < 0)} baissent')
top = sorted(D.items(), key=lambda z: -abs(z[1]))[:5]; print('plus gros écarts (id, Δ avec − sans) :', [(p, round(v, 3), lq[p]) for p, v in top])
