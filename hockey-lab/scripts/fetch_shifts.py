"""Télécharge les présences (shift charts) LNH. Usage : python3 fetch_shifts.py <saison> [max_matchs]  (2023 = 2023-24)"""
import sys, json, os, subprocess, pandas as pd, concurrent.futures as cf
s = int(sys.argv[1]); mx = int(sys.argv[2]) if len(sys.argv) > 2 else 99999
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); games = sorted(sk[sk.season == s].gameId.unique())[:mx]
os.makedirs(f'/home/claude/lab/shifts/{s}', exist_ok=True)
def one(g):
    f = f'/home/claude/lab/shifts/{s}/{g}.json'
    if os.path.exists(f): return 'skip'
    for _ in range(4):
        r = subprocess.run(['curl', '-sS', '-m', '60', f'https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId={g}'], capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)['data']
            d = [[x['playerId'], x['teamAbbrev'], x['period'], x['startTime'], x['endTime'], x['typeCode']] for x in d]
            json.dump(d, open(f, 'w')); return 'ok' if d else 'vide'
        except Exception: pass
    return 'échec'
with cf.ThreadPoolExecutor(8) as ex: res = list(ex.map(one, games))
print(s, len(games), {k: res.count(k) for k in set(res)})
