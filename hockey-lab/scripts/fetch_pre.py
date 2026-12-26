"""Télécharge les journaux de matchs (LNH, saison régulière) pour le labo.
Usage : python3 fetch_lab.py 2024 [2023 ...]   (2024 = saison 2024-25)
Sortie : /home/claude/lab/raw/<kind>_<ep>_<saison>.json (lignes réduites aux champs utiles)
"""
import json, os, sys, time, subprocess, urllib.parse, concurrent.futures as cf, datetime as dt

B = 'https://api.nhle.com/stats/rest/en'
OUT = '/home/claude/lab/raw'
KEEP = {
    ('skater', 'summary'): ['gameId', 'gameDate', 'playerId', 'skaterFullName', 'teamAbbrev', 'opponentTeamAbbrev', 'homeRoad',
                            'positionCode', 'goals', 'assists', 'ppPoints', 'shPoints', 'shots', 'timeOnIcePerGame'],
    ('skater', 'realtime'): ['gameId', 'playerId', 'hits', 'blockedShots', 'totalShotAttempts', 'emptyNetGoals'],
    ('skater', 'powerplay'): ['gameId', 'playerId', 'ppTimeOnIce', 'ppTimeOnIcePctPerGame'],
    ('XXgoalie', 'summary'): ['gameId', 'gameDate', 'playerId', 'goalieFullName', 'teamAbbrev', 'opponentTeamAbbrev', 'homeRoad',
                            'gamesStarted', 'goalsAgainst', 'saves', 'shotsAgainst', 'shutouts', 'wins', 'losses', 'otLosses', 'timeOnIce'],
    ('team', 'summary'): ['gameId', 'gameDate', 'teamId', 'teamFullName', 'homeRoad', 'opponentTeamAbbrev', 'goalsFor', 'goalsAgainst',
                          'shotsForPerGame', 'shotsAgainstPerGame', 'wins', 'losses', 'otLosses'],
    ('team', 'powerplay'): ['gameId', 'teamId', 'ppTimeOnIcePerGame', 'ppOpportunities', 'powerPlayGoalsFor'],
}
SORT = urllib.parse.quote(json.dumps([{'property': 'gameId', 'direction': 'ASC'}, {'property': 'playerId', 'direction': 'ASC'}]))
SORT_T = urllib.parse.quote(json.dumps([{'property': 'gameId', 'direction': 'ASC'}, {'property': 'teamId', 'direction': 'ASC'}]))


def get(url, tries=6):
    for i in range(tries):
        try:
            r = subprocess.run(['curl', '-sS', '--max-time', '90', url], capture_output=True, text=True)
            return json.loads(r.stdout)
        except Exception:
            time.sleep(1 + 2 * i)
    raise RuntimeError('échec ' + url[:160])


def windows(y):
    out, a = [], dt.date(y, 9, 15)
    while a < dt.date(y, 10, 20):
        b = a + dt.timedelta(days=7); out.append((a.isoformat(), b.isoformat())); a = b
    return out


def page(args):
    kind, ep, s, a, b, start = args
    e = urllib.parse.quote(f'seasonId={s} and gameTypeId=1 and gameDate>="{a}" and gameDate<"{b}"')
    so = SORT_T if kind == 'team' else SORT
    d = get(f'{B}/{kind}/{ep}?isAggregate=false&isGame=true&start={start}&limit=100&sort={so}&cayenneExp={e}')
    keep = KEEP[(kind, ep)]
    return d.get('total', 0), [{k: x.get(k) for k in keep} for x in d.get('data', [])]


def season(y, ex):
    s = f'{y}{y + 1}'
    for kind, ep in [k for k in KEEP if k[0] == 'skater']:
        path = f'{OUT}/pre_{kind}_{ep}_{s}.json'
        if os.path.exists(path):
            print(path, 'cache', flush=True); continue
        t0 = time.time(); W = windows(y)
        firsts = list(ex.map(page, [(kind, ep, s, a, b, 0) for a, b in W]))
        rows, jobs = [], []
        for (a, b), (tot, r) in zip(W, firsts):
            rows += r
            jobs += [(kind, ep, s, a, b, st) for st in range(100, tot, 100)]
        for tot, r in ex.map(page, jobs): rows += r
        seen = set(); uniq = []
        idk = 'teamId' if kind == 'team' else 'playerId'
        for x in rows:
            k = (x['gameId'], x[idk])
            if k not in seen: seen.add(k); uniq.append(x)
        exp = sum(t for t, _ in firsts)
        json.dump(uniq, open(path, 'w'))
        print(path, len(uniq), 'attendu', exp, f'{time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    with cf.ThreadPoolExecutor(int(os.environ.get('W', '16'))) as ex:
        for y in map(int, sys.argv[1:]): season(y, ex)
