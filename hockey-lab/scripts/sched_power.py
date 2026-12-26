"""Force hebdomadaire : × 3 matchs (app actuelle) contre calendrier réel jour par jour (alignement optimal chaque soir).
Données : récapitulatifs ESPN des semaines 1 à 11 (alignements quotidiens, points), FP/match Xavier actuels (même pour A et B).
Cible : points réels des patineurs alignés de chaque équipe dans la semaine. Patineurs seulement (10 A, 6 D, 2 UTIL)."""
import json, glob, numpy as np
D = json.load(open('/home/claude/lab/draft26/appdata_new.json'))
pg = {}
for t in D['teams']:
    for p in t['players']: pg[p['name']] = (p.get('perGame') or 0, p['grp'])
for p in D['waivers']: pg.setdefault(p['name'], (p.get('perGame') or 0, p['grp']))
TEAM = {p['name']: p['nhl'] for t in D['teams'] for p in t['players']}; TEAM.update({p['name']: p['nhl'] for p in D['waivers'] if p['name'] not in TEAM})
TG = {t: {x[0] for x in v} for t, v in D['teamGames'].items()}
grpOf = lambda n, slot: pg.get(n, (0, 'D' if slot == 4 else 'F'))[1]
val = lambda n: pg.get(n, (2.0, ''))[0] or 2.0
def best(cands):   # cands: [(valeur, grp)] -> somme 10 F + 6 D + 2 UTIL
    F = sorted([v for v, g in cands if g == 'F'], reverse=True); Dd = sorted([v for v, g in cands if g == 'D'], reverse=True)
    rest = F[10:] + Dd[6:]; return sum(F[:10]) + sum(Dd[:6]) + sum(sorted(rest, reverse=True)[:2])
rows = []
for f in sorted(glob.glob('/home/claude/lab/draft26/r*.json')):
    R = json.load(open(f)); nd = len(R['days']); ops = {}
    for g in R['games']: ops[str(g['a'])] = str(g['b']); ops[str(g['b'])] = str(g['a'])
    for tid in R['teams']:
        act = A = B = B0 = 0; roster0 = None
        for day in R['days']:
            ro = day['t'].get(tid, []);
            if roster0 is None: roster0 = ro
            sk = [(n, s, pts) for n, s, pts in ro if s != 5 and grpOf(n, s) != 'G']
            act += sum(pts for n, s, pts in sk if s in (3, 4, 6) and pts is not None)
            r0 = [(n, s) for n, s, pts in (roster0 or []) if s not in (5, 8) and grpOf(n, s) != 'G']
            B0 += best([(val(n), grpOf(n, s)) for n, s in r0 if day['d'] in TG.get(TEAM.get(n, ''), set())])
            B += best([(val(n), grpOf(n, s)) for n, s, pts in sk if s != 8 and pts is not None])
        # A : force statique = meilleur alignement de l'effectif du début de semaine × 3 matchs × (jours / 7)
        A = best([(val(n), grpOf(n, s)) for n, s, pts in (roster0 or []) if s not in (5, 8) and grpOf(n, s) != 'G']) * 3 * nd / 7
        rows.append(dict(per=R['per'], t=tid, act=act, A=A, B=B, B0=B0, op=ops.get(tid)))
import pandas as pd
X = pd.DataFrame(rows); X = X[X.per >= 4]; print('équipes-semaines :', len(X), 'semaines', sorted(X.per.unique()))
for c in ['A', 'B0', 'B']:
    # étalonnage simple (ratio moyen) appris sur les semaines précédentes seulement
    errs = []
    for per in sorted(X.per.unique())[1:]:
        tr, te = X[X.per < per], X[X.per == per]; k = tr.act.sum() / tr[c].sum(); errs += list(np.abs(te[c] * k - te.act))
    print(f"{c} ({dict(A='× 3 matchs, effectif du lundi', B0='calendrier réel, effectif du lundi (sans regarder les moves)', B='calendrier réel, effectifs quotidiens réels')[c]}) : corrélation {np.corrcoef(X[c], X.act)[0,1]:.3f} · erreur moyenne (hors échantillon) {np.mean(errs):.1f} FP")
# duels : qui gagne (patineurs seulement)
M = X.merge(X, left_on=['per', 'op'], right_on=['per', 't'], suffixes=('', '_o')); M = M[M.t < M.op]
for c in ['A', 'B0', 'B']: print(f"duels : bon gagnant prévu avec {c} : {((M[c] > M[c + '_o']) == (M.act > M.act_o)).mean():.0%} (n={len(M)})")
print(X.groupby('per')[['act','A','B0','B']].mean().round(1))
