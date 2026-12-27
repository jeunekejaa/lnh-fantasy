"""Resume officiel des buts (api-web /gamecenter/<id>/landing, summary.scoring : force pp/sh/ev par but) -> nhl_landing/<saison>/<id>.json.gz.
Sert a corriger les matchs ou situationCode du play-by-play est faux (ex. 79 matchs de 2019-20 figes a 1551). Reprise : ce qui existe est saute."""
import json, gzip, os, sys, time, urllib.request, urllib.error, collections, glob
from concurrent.futures import ThreadPoolExecutor
L = '/home/claude/lab/'
def get(u):
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=45) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(5 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
def one(f):
    s, g = f.split('/')[-2], f.split('/')[-1][:10]; o = f'{L}nhl_landing/{s}/{g}.json.gz'
    if os.path.exists(o): return 'saute'
    d = get(f'https://api-web.nhle.com/v1/gamecenter/{g}/landing')
    if not d: return 'erreur'
    os.makedirs(os.path.dirname(o), exist_ok=True)
    with gzip.open(o + '.tmp', 'wt') as w: json.dump({'scoring': (d.get('summary') or {}).get('scoring', [])}, w)
    os.replace(o + '.tmp', o); return 'ok'
for y in sys.argv[1].split(','):
    fs = sorted(glob.glob(f'{L}nhl_box/{y}/*.json.gz'))
    with ThreadPoolExecutor(8) as ex: c = collections.Counter(ex.map(one, fs))
    print('FIN', y, len(fs), dict(c), flush=True)
