import json, subprocess, urllib.parse, unicodedata, re
B = 'https://api.nhle.com/stats/rest/en'
def get(u): return json.loads(subprocess.run(['curl', '-sS', '--max-time', '60', u], capture_output=True, text=True).stdout)
ex = lambda y: urllib.parse.quote(f'seasonId={y}{y+1} and gameTypeId=2')
norm = lambda x: re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', x).encode('ascii', 'ignore').decode().lower())
sv, sh = {}, {}; lsv = lsa = 0
for i, (y, w) in enumerate([(2026, 1), (2025, 1), (2024, .6), (2023, .35)]):
    for st in (0, 100, 200):
        for x in get(f'{B}/goalie/summary?isAggregate=false&isGame=false&start={st}&limit=100&cayenneExp={ex(y)}')['data']:
            n = x['goalieFullName']; sv[n] = sv.get(n, 0) + w * (x['saves'] or 0); sh[n] = sh.get(n, 0) + w * (x['shotsAgainst'] or 0)
            if i == 1: lsv += x['saves'] or 0; lsa += x['shotsAgainst'] or 0
lg = lsv / lsa
gm = {'lgsv': round(lg - 0.006, 4), 'sv': {n: round((sv[n] + 3000 * (lg - 0.006)) / (sh[n] + 3000), 4) for n in sv}, 't': {}}
tri = {t['id']: t['triCode'] for t in get(f'{B}/team')['data']}
ly = {t['teamId']: (t['goalsForPerGame'], t['goalsAgainstPerGame']) for t in get(f'{B}/team/summary?isAggregate=false&isGame=false&start=0&limit=50&cayenneExp={ex(2025)}')['data']}
for t in get(f'{B}/team/summary?isAggregate=false&isGame=false&start=0&limit=50&cayenneExp={ex(2026)}')['data']:
    l = ly.get(t['teamId'], (None, None)); gm['t'][tri[t['teamId']]] = [l[0], l[1], t['shotsForPerGame'], t['shotsAgainstPerGame'], t['gamesPlayed']]
print('gardiens', len(gm['sv']), 'équipes', len(gm['t']), 'ligue', gm['lgsv'])
top = sorted(gm['sv'].items(), key=lambda x: -x[1]); print('meilleurs', top[:4], 'pires', top[-3:])
D = json.load(open('live2.json')); D['gm'] = gm; json.dump(D, open('live_gm.json', 'w'))
