import pandas as pd, subprocess, os, io, concurrent.futures as cf
import json
# Copie adaptée : gardiens de gl.pkl s'il existe, sinon pids_goalies.json ; 4 fils ; vérification seulement avec gl.pkl.
GL = os.path.exists('/home/claude/lab/gl.pkl')
if GL: gl = pd.read_pickle('/home/claude/lab/gl.pkl'); ids = sorted(gl[gl.season >= 2015].gid.unique())
else: ids = sorted(int(p) for p in json.load(open('/home/claude/lab/pids_goalies.json')))
os.makedirs('/home/claude/lab/mpg', exist_ok=True)
def one(p):
    f = f'/home/claude/lab/mpg/{p}.pkl'
    if os.path.exists(f): return 'skip'
    r = subprocess.run(['curl', '-sS', '-m', '90', f'https://moneypuck.com/moneypuck/playerData/careers/gameByGame/regular/goalies/{p}.csv'], capture_output=True)
    if r.returncode or not r.stdout.startswith(b'playerId'): return 'miss'
    d = pd.read_csv(io.BytesIO(r.stdout)); d[d.situation.isin(['all', '5on5', '4on5'])][['playerId', 'season', 'gameId', 'playerTeam', 'situation', 'icetime', 'xGoals', 'goals', 'unblocked_shot_attempts', 'highDangerShots', 'highDangerxGoals', 'highDangerGoals', 'ongoal']].to_pickle(f); return 'ok'
with cf.ThreadPoolExecutor(4) as ex: res = list(ex.map(one, ids))
print(len(ids), {k: res.count(k) for k in set(res)})
M = pd.concat([pd.read_pickle(f'/home/claude/lab/mpg/{p}.pkl') for p in ids if os.path.exists(f'/home/claude/lab/mpg/{p}.pkl')])
M.to_pickle('/home/claude/lab/mpg_games.pkl')
if not GL: raise SystemExit('mpg_games.pkl écrit ; vérification sautée (pas de gl.pkl)')
a = M[M.situation == 'all'].merge(gl[['gid', 'gameId', 'goalsAgainst', 'season']].rename(columns={'gid': 'playerId'}), on=['playerId', 'gameId'])
print('couverture :', len(a) / len(gl[gl.season >= 2015]), '· buts contre identiques :', (a.goals == a.goalsAgainst).mean())
