# j3 (A_strange_prod) : boxscores + play-by-play LNH 2026-27 (matchs 380 a 700) pour prolonger sk.pkl (qui s'arrete au 25 nov.).
# Sortie : lab/jan3/A_strange_prod/raw/{bx,pbp}_<id>.json, puis g26.pkl (une ligne par patineur x match, memes colonnes que sk).
import json, os, subprocess, concurrent.futures as cf, pandas as pd, numpy as np
OUT = '/home/claude/lab/jan3/A_strange_prod/raw/'
def get(u, f):
    if os.path.exists(f) and os.path.getsize(f) > 1000: return json.load(open(f))
    for _ in range(4):
        r = subprocess.run(['curl', '-sS', '-m', '60', u], capture_output=True, text=True)
        try: d = json.loads(r.stdout); json.dump(d, open(f, 'w')); return d
        except Exception: pass
def one(i):
    gid = 2026020000 + i
    b = get(f'https://api-web.nhle.com/v1/gamecenter/{gid}/boxscore', OUT + f'bx_{gid}.json')
    if not b or b.get('gameState') not in ('OFF', 'FINAL'): return []
    p = get(f'https://api-web.nhle.com/v1/gamecenter/{gid}/play-by-play', OUT + f'pbp_{gid}.json')
    home, away = b['homeTeam'], b['awayTeam']; hid = home['id']
    pp = {}; sh = {}
    for e in p.get('plays', []):
        if e.get('typeDescKey') != 'goal': continue
        sc = e.get('situationCode', '1551'); ag, ask, hsk, hg = int(sc[0]), int(sc[1]), int(sc[2]), int(sc[3])
        effA = ask - (1 - ag); effH = hsk - (1 - hg); d = e['details']; isH = d.get('eventOwnerTeamId') == hid
        me, op = (effH, effA) if isH else (effA, effH)
        for k in ('scoringPlayerId', 'assist1PlayerId', 'assist2PlayerId'):
            q = d.get(k)
            if q is None: continue
            if me > op: pp[q] = pp.get(q, 0) + 1
            elif me < op: sh[q] = sh.get(q, 0) + 1
    rows = []
    for side, tm, opp, h in (('homeTeam', home, away, 1), ('awayTeam', away, home, 0)):
        for grp in ('forwards', 'defense'):
            for x in b['playerByGameStats'][side][grp]:
                m, s = x['toi'].split(':'); toi = int(m) + int(s) / 60
                if toi <= 0: continue
                rows.append(dict(gameId=gid, gameDate=b['gameDate'], pid=x['playerId'], name=x['name']['default'], team=tm['abbrev'], opp=opp['abbrev'], home=h,
                                 positionCode=x['position'], g=x['goals'], a=x['assists'], ppp=pp.get(x['playerId'], 0), shp=sh.get(x['playerId'], 0),
                                 sog=x['sog'], hit=x['hits'], blk=x['blockedShots'], toi=toi, season=2026))
    return rows
with cf.ThreadPoolExecutor(4) as ex: R = [r for rr in ex.map(one, range(380, 701)) for r in rr]
G = pd.DataFrame(R); G['grp'] = np.where(G.positionCode == 'D', 'D', 'F')
G['fp'] = 3 * G.g + 2 * G.a + .5 * G.ppp + .5 * G.shp + .2 * G.sog + .2 * G.hit + .4 * G.blk
G.to_pickle('/home/claude/lab/jan3/A_strange_prod/g26.pkl')
print(len(G), 'lignes', G.gameId.nunique(), 'matchs, dernier', G.gameDate.max(), 'id max', G.gameId.max())
