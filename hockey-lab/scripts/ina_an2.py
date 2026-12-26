import json, collections
R = json.load(open('rows.json'))
act = [r for r in R if r['sl'] not in (7, 8)]
dead = [r for r in act if r['out']]
print('matchs-joueurs actifs', len(act), '· cases mortes (actif, équipe joue, il ne joue pas)', len(dead), f'({len(dead)/len(act):.1%})')
# par équipe
by = collections.Counter(r['team'] for r in dead); wk = collections.defaultdict(set)
for r in dead: wk[r['team']].add(r['per'])
print('\nPar équipe (cases mortes sur 10 semaines, semaines touchées):')
for t, c in by.most_common(): print(f'  {t[:28]:28s} {c:3d}  sem. {sorted(wk[t])}')
# selon le nombre de places IR occupées ce jour-là
print('\nSelon les IR occupées ce jour-là :')
for k in (0, 1, 2):
    a = [r for r in act if r['nir'] == k]; d = [r for r in a if r['out']]
    print(f'  IR occupées={k}: {len(d)}/{len(a)} = {len(d)/max(1,len(a)):.2%} des cases actives sont mortes')
# blessés (absents) : où sont-ils rangés ? un joueur "absent" = n'a pas joué alors que son équipe jouait
outs = [r for r in R if r['out']]
print('\nJoueurs absents (équipe joue, lui non), où le gérant les a mis :')
for k in (0, 1, 2):
    o = [r for r in outs if r['nir'] == k]; c = collections.Counter('IR' if r['sl'] == 8 else 'banc' if r['sl'] == 7 else 'ACTIF' for r in o)
    print(f'  IR occupées={k}: {dict(c)}  → actif {c["ACTIF"]/max(1,len(o)):.0%}')
