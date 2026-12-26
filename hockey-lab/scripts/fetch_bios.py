import json, subprocess, urllib.parse, os
B = 'https://api.nhle.com/stats/rest/en'; out = {}
for y in range(2021, 2026):
    e = urllib.parse.quote(f'seasonId={y}{y+1} and gameTypeId=2'); st = 0
    while True:
        d = json.loads(subprocess.run(['curl', '-sS', '--max-time', '60', f'{B}/skater/bios?isAggregate=false&isGame=false&start={st}&limit=100&cayenneExp={e}'], capture_output=True, text=True).stdout)
        for x in d['data']: out[x['playerId']] = x.get('birthDate')
        st += 100
        if st >= d['total']: break
json.dump(out, open('/home/claude/lab/bios.json', 'w')); print('dates de naissance', len(out))
