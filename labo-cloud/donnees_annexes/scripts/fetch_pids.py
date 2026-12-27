# Liste des patineurs LNH (saison régulière) 2007-08 à 2026-27, pour lancer fetch_careers sans attendre sk.pkl.
import json, subprocess, urllib.parse, time
B = 'https://api.nhle.com/stats/rest/en'; out = {}
SORT = urllib.parse.quote(json.dumps([{'property': 'points', 'direction': 'DESC'}, {'property': 'playerId', 'direction': 'ASC'}], separators=(',', ':')))
def get(u):
    for i in range(5):
        try:
            d = json.loads(subprocess.run(['curl', '-sS', '--max-time', '60', u], capture_output=True, text=True).stdout)
            if 'data' in d: return d
        except Exception: pass
        time.sleep(2 + 3 * i)
    raise RuntimeError('échec ' + u[:200])
for y in range(2007, 2027):
    e = urllib.parse.quote(f'gameTypeId=2 and seasonId<={y}{y+1} and seasonId>={y}{y+1}'); st = 0
    while True:
        d = get(f'{B}/skater/summary?isAggregate=false&isGame=false&sort={SORT}&start={st}&limit=100&cayenneExp={e}')
        for x in d['data']: out.setdefault(x['playerId'], []).append(y)
        st += 100
        if st >= d['total']: break
    print(y, len(out), flush=True)
json.dump(out, open('/home/claude/lab/pids_skaters.json', 'w')); print('patineurs', len(out))
