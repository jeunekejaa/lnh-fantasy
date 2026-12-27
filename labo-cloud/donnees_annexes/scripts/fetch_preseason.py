import sys, json, os, subprocess, concurrent.futures as cf, datetime as dt
OUT = '/home/claude/lab/pre'; os.makedirs(OUT, exist_ok=True)
def get(u):
    for _ in range(4):
        try: return json.loads(subprocess.run(['curl', '-sS', '-L', '--max-time', '60', u], capture_output=True, text=True).stdout)
        except Exception: pass
    return None
ids = {}
for y in [int(a) for a in sys.argv[1:]] or [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]:
    d = dt.date(y, 8, 20)
    while d < dt.date(y, 10, 20):
        s = get(f'https://api-web.nhle.com/v1/schedule/{d.isoformat()}')
        for w in (s or {}).get('gameWeek', []):
            for g in w['games']:
                if g.get('gameType') == 1: ids[g['id']] = y
        d += dt.timedelta(days=7)
print('matchs préparatoires', len(ids), {y: sum(1 for v in ids.values() if v == y) for y in sorted(set(ids.values()))}, flush=True)
def one(g):
    p = f'{OUT}/{g}.json'
    if os.path.exists(p): return 1
    b = get(f'https://api-web.nhle.com/v1/gamecenter/{g}/boxscore'); sh = get(f'https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId={g}'); pb = get(f'https://api-web.nhle.com/v1/gamecenter/{g}/play-by-play')
    if not b: return 0
    json.dump({'y': ids[g], 'box': b.get('playerByGameStats'), 'home': (b.get('homeTeam') or {}).get('abbrev'), 'away': (b.get('awayTeam') or {}).get('abbrev'),
               'sh': (sh or {}).get('data', []), 'pbp': {'plays': (pb or {}).get('plays', []), 'awayTeam': (pb or {}).get('awayTeam'), 'rosterSpots': (pb or {}).get('rosterSpots', [])}}, open(p, 'w'))
    return 1
with cf.ThreadPoolExecutor(6) as ex: r = list(ex.map(one, ids))
print('téléchargés', sum(r), '/', len(ids))
