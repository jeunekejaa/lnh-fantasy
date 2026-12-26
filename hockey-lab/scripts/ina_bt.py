import json, re, unicodedata, collections, math
def nm(s): s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
N = json.load(open('nhl_part.json'))
played = collections.defaultdict(set); tgames = collections.defaultdict(list); lastteam = {}
for d, a, h, ps in sorted(N['box']):
    tgames[a].append(d); tgames[h].append(d)
    for pid, n, ab in ps: played[d].add(pid); lastteam.setdefault(pid, []).append((d, ab))
pid = {}
for f, k in (('../dfo/sk_summary.json', 'skaterFullName'),):
    for x in json.load(open(f)):
        pid[nm(x[k])] = x['playerId']
        if x['skaterFullName'] == 'Elias Pettersson': pid['eliasnpettersson' if x['positionCode'] == 'D' else 'eliaspettersson'] = x['playerId']
R2 = json.load(open('rows2.json'))
def team_at(i, day):
    t = [ab for d, ab in lastteam.get(i, []) if d < day]; return t[-1] if t else None
def missed_last(i, day):
    """Absent au dernier match de son équipe avant `day` (connu le lundi matin)."""
    if i is None: return True                      # jamais joué de la saison
    t = team_at(i, day)
    if not t: return True
    prev = [d for d in tgames[t] if d < day]
    return bool(prev) and i not in played[prev[-1]]
CAL = {(r['per'], nm(r['team'])): r for r in json.load(open('cal2.json')) if r.get('src') == 'lundi'}
ESP = {nm(r['espn']): nm(r['team']) for r in json.load(open('cal2.json'))}
res = []
for p in range(2, 11):
    R = json.load(open(f'recap{p}.json')); T = R['teams']; day0 = R['days'][0]['d']
    hist = [r for r in R2 if r['per'] < p and r['out'] and r['known']]
    for tid, ps in R['days'][0]['t'].items():
        team = T[tid]; nir = sum(1 for n, sl, pt in ps if sl == 8)
        h = [r for r in hist if r['team'] == team]; a = sum(1 for r in h if r['sl'] not in (7, 8))
        pm = (10 * 0.28 + a) / (10 + len(h))          # taux du gérant (semaines passées seulement), ramené vers la ligue
        pred = 0.0; who = []
        for n, sl, pt in ps:
            if sl in (5, 7, 8): continue
            i = pid.get(nm(n))
            if not missed_last(i, day0): continue
            g = sum(1 for d in R['days'] if any(x[0] == n and x[2] is not None for x in d['t'][tid]))
            pred += g * pm; who.append(n)
        act = sum(1 for r in R2 if r['per'] == p and r['team'] == team and r['out'] and r['known'] and r['sl'] not in (7, 8))
        res.append(dict(per=p, team=team, pm=round(pm, 2), pred=round(pred, 2), act=act, who=who, nir=nir))
json.dump(res, open('bt_res.json', 'w'))
import numpy as np
P = np.array([r['pred'] for r in res]); A = np.array([r['act'] for r in res])
print('équipes-semaines', len(res), '· cases mortes connues réelles', A.sum(), '· prédites', round(P.sum(), 1))
print('corrélation prédit/réel', round(np.corrcoef(P, A)[0, 1], 3), '· erreur moy. si on prédit 0 :', round(A.mean(), 2), '· avec la prédiction :', round(np.abs(P - A).mean(), 2))
# effet sur les chances du lundi (semaines 6-10, prévisions réellement notées le lundi)
for L in (0, 1.5, 2.0, 2.5, 3.0):
    br = []; 
    for (per, t), c in CAL.items():
        if per > 10 or 'win' not in c: continue
        ra = next((r for r in res if r['per'] == per and ESP.get(nm(r['team']), nm(r['team'])) == t), None)
        rb = next((r for r in res if r['per'] == per and ESP.get(nm(r['team']), nm(r['team'])) == nm(c['opp'])), None)
        if not ra or not rb: continue
        mu = (c['me'] - L * ra['pred']) - (c['op'] - L * rb['pred'])
        sa, sb = (c['hi'] - c['me']) / 1.2816, (c['ohi'] - c['op']) / 1.2816
        pr = 0.5 * (1 + math.erf(mu / math.sqrt(sa * sa + sb * sb) / math.sqrt(2)))
        br.append((pr - c['win']) ** 2)
    print(f'perte par case morte = {L} FP : Brier lundi = {np.mean(br):.4f} (n={len(br)})')
