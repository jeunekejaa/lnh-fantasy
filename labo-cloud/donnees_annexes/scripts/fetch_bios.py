# Copie adaptée (26 déc. 2026) : l'API stats exige maintenant la forme « canonique » du site (gameTypeId d'abord, seasonId<= et >=, tri explicite).
import json, subprocess, urllib.parse, time
B = 'https://api.nhle.com/stats/rest/en'; out = {}
SORT = urllib.parse.quote(json.dumps([{'property': 'lastName', 'direction': 'ASC_CI'}, {'property': 'skaterFullName', 'direction': 'ASC_CI'}, {'property': 'playerId', 'direction': 'ASC'}], separators=(',', ':')))
def get(u):
    for i in range(5):
        try:
            d = json.loads(subprocess.run(['curl', '-sS', '--max-time', '60', u], capture_output=True, text=True).stdout)
            if 'data' in d: return d
        except Exception: pass
        time.sleep(2 + 3 * i)
    raise RuntimeError('échec ' + u[:200])
for y in range(2021, 2026):
    e = urllib.parse.quote(f'gameTypeId=2 and seasonId<={y}{y+1} and seasonId>={y}{y+1}'); st = 0
    while True:
        d = get(f'{B}/skater/bios?isAggregate=false&isGame=false&sort={SORT}&start={st}&limit=100&cayenneExp={e}')
        for x in d['data']: out[x['playerId']] = x.get('birthDate')
        st += 100
        if st >= d['total']: break
    print(y, len(out), flush=True)
json.dump(out, open('/home/claude/lab/bios.json', 'w')); print('dates de naissance', len(out))
