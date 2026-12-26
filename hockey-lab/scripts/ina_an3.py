import json, collections
R = json.load(open('rows.json'))
R = [r for r in R if r['sl'] != 5]                           # gardiens exclus (un auxiliaire « ne joue pas » normalement)
R.sort(key=lambda r: (r['team'], r['n'], r['d']))
prev = {}
for r in R:                                                  # a-t-il manqué le match précédent de son équipe ? (connu au moment d'aligner)
    k = (r['team'], r['n']); r['known'] = prev.get(k, False); prev[k] = r['out']
act = [r for r in R if r['sl'] not in (7, 8)]
dead = [r for r in act if r['out']]; deadK = [r for r in dead if r['known']]
print(f'patineurs actifs : {len(act)} matchs · cases mortes {len(dead)} ({len(dead)/len(act):.1%}) · dont absence CONNUE (déjà absent au match d\'avant) {len(deadK)} ({len(deadK)/len(act):.1%})')
print('\nCases mortes « connues » par équipe :')
by = collections.Counter(r['team'] for r in deadK)
for t, c in by.most_common(): print(f'  {t[:28]:28s} {c:3d}  ({c/10:.1f} par semaine)')
print('\nAbsence connue : où le gérant laisse le joueur, selon les IR occupées')
outs = [r for r in R if r['out'] and r['known']]
for k in (0, 1, 2):
    o = [r for r in outs if r['nir'] == k]; c = collections.Counter('IR' if r['sl'] == 8 else 'banc' if r['sl'] == 7 else 'ACTIF' for r in o)
    print(f'  IR={k}: {dict(c)} → laissé ACTIF {c["ACTIF"]/max(1,len(o)):.0%}  (n={len(o)})')
print('\nPar équipe, IR pleines (2) vs pas pleines : part des absences connues laissées actives')
for t in sorted(set(r['team'] for r in outs)):
    s = []
    for full in (False, True):
        o = [r for r in outs if r['team'] == t and (r['nir'] == 2) == full]
        a = sum(1 for r in o if r['sl'] not in (7, 8))
        s.append(f'{a}/{len(o)}' + (f' ({a/len(o):.0%})' if o else ''))
    print(f'  {t[:28]:28s} IR pas pleines: {s[0]:12s} IR pleines: {s[1]}')
json.dump(R, open('rows2.json', 'w'))
