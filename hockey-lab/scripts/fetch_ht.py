"""HockeyTech (AHL, OHL, WHL, LHJMQ) : saisons régulières, alignements (avec dates de naissance) et statistiques des patineurs par saison.
Usage : python3 fetch_ht.py ahl"""
import json, os, sys, subprocess, re, concurrent.futures as cf
KEYS = {'ahl': '50c2cd9b5e18e390', 'ohl': 'f1aa699db3d81487', 'whl': '41b145a848f4bd67', 'lhjmq': 'f322673b6bcae299'}
lg = sys.argv[1]; B = f'https://lscluster.hockeytech.com/feed/index.php?key={KEYS[lg]}&client_code={lg}&lang=en&fmt=json'
OUT = f'/home/claude/lab/prospects/ht/{lg}'; os.makedirs(OUT, exist_ok=True)
def get(u):
    for _ in range(4):
        r = subprocess.run(['curl', '-sS', '-m', '60', u], capture_output=True, text=True)
        t = r.stdout.strip()
        if t.startswith('(') and t.endswith(')'): t = t[1:-1]
        try: return json.loads(t)
        except Exception: pass
    return None
S = get(B + '&feed=modulekit&view=seasons')['SiteKit']['Seasons']
reg = [s for s in S if re.search(r'regular', s['season_name'], re.I) and not re.search(r'pre|exhib', s['season_name'], re.I)]
yr = lambda s: int(re.search(r'(19|20)\d\d', s['season_name']).group(0))
reg = [s for s in reg if yr(s) >= 2003]
print(lg, len(reg), 'saisons', [s['season_name'] for s in reg][:3], flush=True)
def season(s):
    sid = s['season_id']; f = f'{OUT}/{sid}.json'
    if os.path.exists(f): return 'skip'
    teams = (get(B + f'&feed=modulekit&view=teamsbyseason&season_id={sid}') or {}).get('SiteKit', {}).get('Teamsbyseason', [])
    ros = []
    for t in teams:
        r = (get(B + f'&feed=modulekit&view=roster&team_id={t["id"]}&season_id={sid}') or {}).get('SiteKit', {}).get('Roster', [])
        ros += [{k: x.get(k) for k in ('player_id', 'first_name', 'last_name', 'birthdate', 'position', 'height', 'weight')} | {'team': t.get('name')} for x in r if isinstance(x, dict) and x.get('player_id')]
    st = []
    for lid in ([s.get('league_id')] if s.get('league_id') else []) + ['4', '1', '2', '3', '5', '6', '7']:
        d = get(B + f'&feed=statviewfeed&view=players&season={sid}&team=all&position=skaters&rookies=0&statsType=standard&league_id={lid}&limit=5000&sort=points')
        try: st = [x['row'] for x in d[0]['sections'][0]['data']]
        except Exception: st = []
        if st: break
    json.dump({'season': s['season_name'], 'year': yr(s), 'roster': ros, 'stats': st}, open(f, 'w'))
    return f'{s["season_name"]}: {len(ros)} alignés, {len(st)} stats'
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(season, reg): print(' ', r, flush=True)
