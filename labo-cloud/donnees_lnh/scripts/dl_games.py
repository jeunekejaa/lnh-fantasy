"""Couche 1 (version reconstruction 26 dec. 2026, d'apres scripts/nhl_dl.py du tronc).
Par match termine : evenements (api-web play-by-play) + presences (api.nhle.com/stats shiftcharts) -> nhl_raw/<saison>/<id>.json.gz
(meme format que nhl_dl.py : {'pbp':..., 'shifts':[...]}) ; presences vides ou incompletes -> rapports HTML officiels (shifts_html.py),
marquees 'source_presences':'HTML'. Boxscore api-web -> nhl_box/<saison>/<id>.json.gz (pour les journaux de matchs).
Usage : dl_games.py 2026,2025,... [gameType=2]   Reprise : ce qui existe est saute. 8 requetes en parallele max."""
import json, gzip, os, sys, time, urllib.request, urllib.error, collections
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
sys.path.insert(0, '/home/claude/lnh-fantasy/hockey-lab/scripts'); import shifts_html as SH
L = '/home/claude/lab/'
seasons = [int(s) for s in sys.argv[1].split(',')]; GT = int(sys.argv[2]) if len(sys.argv) > 2 else 2
RAW = L + ('nhl_raw/' if GT == 2 else 'nhl_raw_series/'); BOX = L + ('nhl_box/' if GT == 2 else 'nhl_box_series/')
S = pd.read_pickle(L + 'schedule.pkl'); today = time.strftime('%Y-%m-%d')
def get(u, tries=6):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=45) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return {'_err': '404'}
            time.sleep(5 * (k + 1) if e.code == 429 else 2 * (k + 1))
        except Exception as e:
            if k == tries - 1: return {'_err': str(e)}
            time.sleep(2 * (k + 1))
    return {'_err': 'echec'}
def complete(sh):
    return len(sh) >= 400 and len({x.get('teamAbbrev') for x in sh}) == 2
def one(g):
    s = str(g)[:4]; f = f'{RAW}{s}/{g}.json.gz'; fb = f'{BOX}{s}/{g}.json.gz'; st = []
    os.makedirs(RAW + s, exist_ok=True); os.makedirs(BOX + s, exist_ok=True)
    if not os.path.exists(fb):
        b = get(f'https://api-web.nhle.com/v1/gamecenter/{g}/boxscore')
        if '_err' in b: st.append('box_err')
        else:
            with gzip.open(fb + '.tmp', 'wt') as o: json.dump(b, o)
            os.replace(fb + '.tmp', fb); st.append('box_ok')
    if os.path.exists(f): return 'saute' if not st else '+'.join(st)
    pbp = get(f'https://api-web.nhle.com/v1/gamecenter/{g}/play-by-play')
    if '_err' in pbp: return 'pbp_err'
    sh = get(f'https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId={g}')
    if '_err' in sh: return 'sh_err'
    sh = sh.get('data', []); src = 'API'
    if not complete(sh):
        try: R, info = SH.html_shifts(g, pbp)
        except Exception as e: R, info = None, {'exc': str(e)[:80]}
        if R and complete(R): sh, src = R, 'HTML'
        else: src = 'API_incomplet' if sh else 'aucune'
    d = {'pbp': pbp, 'shifts': sh}
    if src != 'API': d['source_presences'] = src
    with gzip.open(f + '.tmp', 'wt', compresslevel=5) as o: json.dump(d, o)
    os.replace(f + '.tmp', f); return 'ok_' + src
for y in seasons:
    ids = sorted(int(g) for g in S[(S.season == y) & (S.gameType == GT) & S.state.isin(['OFF', 'FINAL']) & (S.date < today)].gameId)
    t0 = time.time(); c = collections.Counter()
    with ThreadPoolExecutor(8) as ex:
        for i, r in enumerate(ex.map(one, ids)):
            c[r] += 1
            if i % 200 == 199: print(y, i + 1, '/', len(ids), dict(c), '%.0f s' % (time.time() - t0), flush=True)
    print('FIN', y, 'type', GT, 'matchs', len(ids), dict(c), '%.0f s' % (time.time() - t0), flush=True)
