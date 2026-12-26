import json, re, unicodedata, collections
def nm(s): s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
N = json.load(open('nhl_part.json'))
played = collections.defaultdict(set)
for d, a, h, ps in N['box']:
    for pid, n, ab in ps: played[d].add(pid)
pid = {}
for f, k in (('../dfo/sk_summary.json', 'skaterFullName'), ('../dfo/g_summary.json', 'goalieFullName')):
    J = json.load(open(f)); J = J['data'] if isinstance(J, dict) else J
    for x in J: pid[nm(x[k])] = x['playerId']
for x in json.load(open('../dfo/sk_summary.json')):
    if x['skaterFullName']=='Elias Pettersson' and x['positionCode']=='D': pid['eliasnpettersson']=x['playerId']
    if x['skaterFullName']=='Elias Pettersson' and x['positionCode']!='D': pid['eliaspettersson']=x['playerId']
rows = []; miss = collections.Counter()
for p in range(1, 11):
    R = json.load(open(f'recap{p}.json')); T = R['teams']
    for day in R['days']:
        d = day['d']
        for tid, ps in day['t'].items():
            nir = sum(1 for n, sl, pt in ps if sl == 8)
            nbn = sum(1 for n, sl, pt in ps if sl == 7)
            for n, sl, pt in ps:
                if pt is None: continue                     # son équipe ne jouait pas
                i = pid.get(nm(n)); out = (i is None) or (i not in played[d])
                if i is None: miss[n] += 1
                rows.append(dict(per=p, d=d, team=T[tid], n=n, sl=sl, pt=pt, out=out, nir=nir, nbn=nbn))
json.dump(rows, open('rows.json', 'w'))
print('lignes', len(rows), 'noms jamais vus en LNH (comptés absents):', miss.most_common(12))
