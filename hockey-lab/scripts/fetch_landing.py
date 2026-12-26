import json, os, subprocess, concurrent.futures as cf
ids = list(json.load(open('/home/claude/lab/drafted.json')))
def one(p):
    f = f'/home/claude/lab/prospects/nhl/{p}.json'
    if os.path.exists(f): return 'skip'
    for _ in range(3):
        r = subprocess.run(['curl', '-sS', '-m', '40', f'https://api-web.nhle.com/v1/player/{p}/landing'], capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
            keep = {k: d.get(k) for k in ['playerId', 'firstName', 'lastName', 'birthDate', 'birthCountry', 'position', 'heightInCentimeters', 'weightInKilograms', 'shootsCatches', 'draftDetails']}
            keep['seasonTotals'] = d.get('seasonTotals', []); json.dump(keep, open(f, 'w')); return 'ok'
        except Exception: pass
    return 'échec'
with cf.ThreadPoolExecutor(10) as ex: res = list(ex.map(one, ids))
print(len(ids), {k: res.count(k) for k in set(res)})
