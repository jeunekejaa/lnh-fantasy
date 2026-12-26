import json, os, subprocess, concurrent.futures as cf, pandas as pd
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); pids = sorted(sk['pid'].unique().tolist())
OUT = '/home/claude/lab/careers.json'; have = json.load(open(OUT)) if os.path.exists(OUT) else {}
todo = [p for p in pids if str(p) not in have]
def get(p):
    for _ in range(4):
        r = subprocess.run(['curl', '-sS', '-L', '--max-time', '40', f'https://api-web.nhle.com/v1/player/{p}/landing'], capture_output=True, text=True).stdout
        try:
            d = json.loads(r)
            st = [[s['season'], s.get('leagueAbbrev'), s.get('gameTypeId'), s.get('gamesPlayed') or 0, s.get('goals') or 0, s.get('assists') or 0] for s in d.get('seasonTotals', []) if s.get('gameTypeId') == 2]
            dd = d.get('draftDetails') or {}
            return str(p), {'st': st, 'pick': dd.get('overallPick'), 'dy': dd.get('year'), 'b': d.get('birthDate'), 'h': d.get('heightInCentimeters'), 'w': d.get('weightInKilograms'), 'pos': d.get('position')}
        except Exception: pass
    return str(p), None
print('à télécharger', len(todo), 'sur', len(pids), flush=True)
with cf.ThreadPoolExecutor(16) as ex:
    for i, (p, v) in enumerate(ex.map(get, todo)):
        if v: have[p] = v
        if i % 500 == 0: json.dump(have, open(OUT, 'w')); print(i, flush=True)
json.dump(have, open(OUT, 'w')); print('total', len(have), 'manquants', sum(1 for p in pids if str(p) not in have))
