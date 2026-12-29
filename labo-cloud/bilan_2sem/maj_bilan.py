"""Mise a jour des donnees 2026-27 pour le journal (d-1.1, g-1.0), sans retelecharger ce qui existe.
- calendrier api-web /v1/schedule/<date> (semaines de 7 jours) -> lab/journal_modeles/sched/<date>.json (les semaines passees ne sont pas refaites)
- boxscores des matchs termines absents de nhl_box/2026 -> nhl_box/2026/<id>.json.gz (meme format que dl_games.py)
- play-by-play (PPP/SHP par situationCode, comme j3_A_fetch.py) -> lab/journal_modeles/pbp/<id>.json.gz
- sortie : lab/journal_modeles/sk_ext.pkl et gl_ext.pkl = lignes des matchs 2026-27 ABSENTS de sk.pkl / gl.pkl (memes colonnes de base)
Usage : maj_donnees.py [jusqu_au=AAAA-MM-JJ (defaut : hier)]   8 requetes en parallele max, reessais avec attente."""
import json, gzip, os, sys, time, datetime as dt, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, numpy as np
L = '/home/claude/lab/'; J = L + 'journal_modeles/'
os.makedirs(J + 'sched', exist_ok=True); os.makedirs(J + 'pbp', exist_ok=True); os.makedirs(L + 'nhl_box/2026', exist_ok=True)
HIER = sys.argv[1] if len(sys.argv) > 1 else (dt.date.today() - dt.timedelta(days=1)).isoformat()

def get(u, tries=6):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=45) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(5 * (k + 1) if e.code == 429 else 2 * (k + 1))
        except Exception:
            time.sleep(2 * (k + 1))
    return None

def week(d0, force=False):
    """calendrier de la semaine commencant a d0 (api-web renvoie 7 jours)."""
    f = f'{J}sched/{d0}.json'
    if os.path.exists(f) and not force: return json.load(open(f))
    d = get(f'https://api-web.nhle.com/v1/schedule/{d0}')
    rows = [dict(gameId=g['id'], date=w['date'], gameType=g['gameType'], state=g['gameState'], home=g['homeTeam']['abbrev'], away=g['awayTeam']['abbrev'],
                 startTimeUTC=g.get('startTimeUTC')) for w in (d or {}).get('gameWeek', []) for g in w['games']]
    json.dump(rows, open(f, 'w'))
    return rows

def schedule(d_from, d_to):
    """calendrier api-web entre deux dates (semaines entierement passees : cache ; sinon rafraichi)."""
    out, d = [], dt.date.fromisoformat(d_from)
    while d <= dt.date.fromisoformat(d_to):
        end = d + dt.timedelta(days=6)
        out += week(d.isoformat(), force=end.isoformat() >= HIER)
        d += dt.timedelta(days=7)
    S = pd.DataFrame(out).drop_duplicates('gameId')
    return S[(S.gameType == 2) & (S.date >= d_from) & (S.date <= d_to)]

def fetch(g):
    fb = f'{L}nhl_box/2026/{g}.json.gz'; fp = f'{J}pbp/{g}.json.gz'
    if not os.path.exists(fb):
        b = get(f'https://api-web.nhle.com/v1/gamecenter/{g}/boxscore')
        if not b or b.get('gameState') not in ('OFF', 'FINAL'): return 'box_absent'
        with gzip.open(fb + '.tmp', 'wt') as o: json.dump(b, o)
        os.replace(fb + '.tmp', fb)
    if not os.path.exists(fp) and not os.path.exists(f'{L}nhl_raw/2026/{g}.json.gz'):
        p = get(f'https://api-web.nhle.com/v1/gamecenter/{g}/play-by-play')
        if not p: return 'pbp_absent'
        with gzip.open(fp + '.tmp', 'wt') as o: json.dump({'plays': p.get('plays', []), 'homeTeam': p.get('homeTeam'), 'awayTeam': p.get('awayTeam')}, o)
        os.replace(fp + '.tmp', fp)
    return 'ok'

def sec(t):
    m, s = t.split(':'); return int(m) * 60 + int(s)

def rows_of(g):
    b = json.load(gzip.open(f'{L}nhl_box/2026/{g}.json.gz'))
    fr = f'{L}nhl_raw/2026/{g}.json.gz'
    plays = json.load(gzip.open(fr))['pbp'].get('plays', []) if os.path.exists(fr) else json.load(gzip.open(f'{J}pbp/{g}.json.gz'))['plays']
    H, A = b['homeTeam'], b['awayTeam']; hid = H['id']; pp, sh = {}, {}
    for e in plays:
        if e.get('typeDescKey') != 'goal' or (e.get('periodDescriptor') or {}).get('periodType') == 'SO': continue
        sc = e.get('situationCode') or '1551'
        if len(sc) != 4 or not sc.isdigit(): continue
        ag, ask, hsk, hg = map(int, sc); effA = ask - (1 - ag); effH = hsk - (1 - hg); d = e['details']; isH = d.get('eventOwnerTeamId') == hid
        me, op = (effH, effA) if isH else (effA, effH)
        if min(ask, hsk) < 3: continue
        for k in ('scoringPlayerId', 'assist1PlayerId', 'assist2PlayerId'):
            q = d.get(k)
            if q is None: continue
            if me > op: pp[q] = pp.get(q, 0) + 1
            elif me < op: sh[q] = sh.get(q, 0) + 1
    SK, GK = [], []
    won_home = (H.get('score') or 0) > (A.get('score') or 0)
    for side, tm, opp, h in (('homeTeam', H, A, 1), ('awayTeam', A, H, 0)):
        for grp in ('forwards', 'defense'):
            for x in b['playerByGameStats'][side][grp]:
                toi = sec(x['toi']) if x.get('toi') else 0
                if toi <= 0: continue
                SK.append(dict(gameId=g, gameDate=b['gameDate'], date=b['gameDate'], pid=x['playerId'], name=x['name']['default'], team=tm['abbrev'], opp=opp['abbrev'],
                               home=h, positionCode=x['position'], g=x['goals'], a=x['assists'], ppp=pp.get(x['playerId'], 0), shp=sh.get(x['playerId'], 0),
                               sog=x['sog'], hit=x['hits'], blk=x['blockedShots'], toi=toi, season=2026))
        gl = b['playerByGameStats'][side]['goalies']; won = won_home if h else not won_home
        for x in gl:
            ga = x.get('goalsAgainst') or 0; t = sec(x['toi']) if x.get('toi') else 0
            GK.append(dict(gameId=g, gameDate=b['gameDate'], date=b['gameDate'], gid=x['playerId'], goalieFullName=x['name']['default'], team=tm['abbrev'], opp=opp['abbrev'],
                           homeRoad='H' if h else 'R', gamesStarted=int(bool(x.get('starter'))), goalsAgainst=ga, saves=x.get('saves') or 0,
                           shotsAgainst=x.get('shotsAgainst') or 0, shutouts=int(won and ga == 0 and t > 0 and sum(1 for y in gl if y.get('toi') and sec(y['toi']) > 0) == 1),
                           wins=int(x.get('decision') == 'W'), losses=int(x.get('decision') == 'L'), otLosses=int(x.get('decision') == 'O'), timeOnIce=t, season=2026))
    return SK, GK

if __name__ == '__main__':
    S = schedule('2026-09-28', HIER)
    sk_ids = set(pd.read_pickle(L + 'sk.pkl', ).query('season == 2026').gameId) if True else set()
    ids = sorted(int(g) for g in S[S.state.isin(['OFF', 'FINAL']) & (S.date <= HIER)].gameId if int(g) not in sk_ids)
    with ThreadPoolExecutor(8) as ex: st = list(ex.map(fetch, ids))
    print('matchs a ajouter', len(ids), pd.Series(st).value_counts().to_dict())
    SK, GK = [], []
    for g, s in zip(ids, st):
        if s != 'ok': continue
        a, b = rows_of(g); SK += a; GK += b
    SK = pd.DataFrame(SK); GK = pd.DataFrame(GK)
    if len(SK):
        SK['grp'] = np.where(SK.positionCode == 'D', 'D', 'F')
        SK['fp'] = 3 * SK.g + 2 * SK.a + .5 * SK.ppp + .5 * SK.shp + .2 * SK.sog + .2 * SK.hit + .4 * SK.blk
    SK.to_pickle(L + 'bilan_2sem/sk_ext.pkl'); GK.to_pickle(L + 'bilan_2sem/gl_ext.pkl')
    print('sk_ext', len(SK), 'lignes', SK.gameId.nunique() if len(SK) else 0, 'matchs ; gl_ext', len(GK), '; dernier', SK.date.max() if len(SK) else None)
