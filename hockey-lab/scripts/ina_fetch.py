import json, subprocess, datetime, os, concurrent.futures as cf
def get(u):
    r = subprocess.run(['curl', '-sL', '--max-time', '30', u], capture_output=True, text=True); return json.loads(r.stdout)
d0, d1 = datetime.date(2026, 9, 29), datetime.date(2026, 12, 6)
dates = [(d0 + datetime.timedelta(i)).isoformat() for i in range((d1 - d0).days + 1)]
games = {}
def sc(d):
    j = get(f'https://api-web.nhle.com/v1/score/{d}'); return d, [(g['id'], g['awayTeam']['abbrev'], g['homeTeam']['abbrev']) for g in j.get('games', []) if g.get('gameType') == 2]
with cf.ThreadPoolExecutor(8) as ex:
    for d, gs in ex.map(sc, dates): games[d] = gs
ids = [(d, g) for d, gs in games.items() for g in gs]
print('matchs', len(ids))
def box(x):
    d, (gid, a, h) = x
    j = get(f'https://api-web.nhle.com/v1/gamecenter/{gid}/boxscore'); out = []
    pb = j.get('playerByGameStats', {})
    for side, ab in (('awayTeam', a), ('homeTeam', h)):
        for grp in ('forwards', 'defense', 'goalies'):
            for p in pb.get(side, {}).get(grp, []):
                if grp == 'goalies' and p.get('toi', '00:00') in ('00:00', None): continue
                out.append((p['playerId'], p['name']['default'], ab))
    return d, a, h, out
res = []
with cf.ThreadPoolExecutor(12) as ex:
    for r in ex.map(box, ids): res.append(r)
json.dump({'games': games, 'box': res}, open('nhl_part.json', 'w'))
print('ok', sum(len(r[3]) for r in res))
