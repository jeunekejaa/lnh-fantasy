"""Journaux de matchs 2026-27 de tous les patineurs (API LNH) + mises en échec et tirs bloqués moyens (résumé « realtime »)."""
import json, subprocess, os, concurrent.futures as cf, pandas as pd
def get(u):
    for _ in range(3):
        r = subprocess.run(['curl', '-sS', '-m', '60', u], capture_output=True, text=True)
        try: return json.loads(r.stdout)
        except Exception: pass
def allp(v):
    out = []
    for st in range(0, 3000, 100):
        d = get(f'https://api.nhle.com/stats/rest/en/skater/{v}?start={st}&limit=100&sort=playerId&cayenneExp=seasonId=20262027%20and%20gameTypeId=2')['data']
        out += d
        if len(d) < 100: break
    return out
S = allp('summary'); RT = allp('realtime')
rt = {x['playerId']: (x.get('hits') or 0, x.get('blockedShots') or 0, x.get('gamesPlayed') or 1) for x in RT}
ids = [(x['playerId'], x['skaterFullName'], x['positionCode']) for x in S]
def one(t):
    p, n, pos = t; f = f'/home/claude/lab/tx/gl/{p}.json'
    if not os.path.exists(f): json.dump(get(f'https://api-web.nhle.com/v1/player/{p}/game-log/20262027/2') or {}, open(f, 'w'))
    return [dict(pid=p, name=n, pos=pos, **{k: g.get(k) for k in ('gameDate', 'goals', 'assists', 'powerPlayPoints', 'shorthandedPoints', 'shots', 'toi')}) for g in json.load(open(f)).get('gameLog', [])]
with cf.ThreadPoolExecutor(10) as ex: rows = [r for rr in ex.map(one, ids) for r in rr]
G = pd.DataFrame(rows)
h = G.pid.map(lambda p: rt.get(p, (0, 0, 1))); G['hit_pg'] = [a / g for a, b, g in h]; G['blk_pg'] = [b / g for a, b, g in h]
G['fp'] = 3 * G.goals + 2 * G.assists + .5 * G.powerPlayPoints + .5 * G.shorthandedPoints + .2 * G.shots + .2 * G.hit_pg + .4 * G.blk_pg
G['gameDate'] = pd.to_datetime(G.gameDate); G.to_pickle('/home/claude/lab/tx/cur_logs.pkl')
print(len(ids), 'patineurs ·', len(G), 'matchs · dernier match', G.gameDate.max().date())
