# drafted.json (identifiants LNH des joueurs repêchés, 2000-2026) — reconstruit via records.nhl.com/site/api/draft (le script d'origine n'a pas été retrouvé).
import json, subprocess, time
ids = {}
for y in range(2000, 2027):
    for i in range(4):
        try: d = json.loads(subprocess.run(['curl', '-sS', '--max-time', '60', f'https://records.nhl.com/site/api/draft?cayenneExp=draftYear={y}'], capture_output=True, text=True).stdout); break
        except Exception: time.sleep(3 + 3 * i)
    n = 0
    for x in d.get('data', []):
        if x.get('playerId'): ids[str(x['playerId'])] = y; n += 1
    print(y, len(d.get('data', [])), 'choix,', n, 'avec identifiant', flush=True)
json.dump(ids, open('/home/claude/lab/drafted.json', 'w')); print('repêchés', len(ids))
