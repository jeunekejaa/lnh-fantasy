"""Télécharge les fichiers match par match MoneyPuck (patineurs) et ne garde que les colonnes utiles."""
import pandas as pd, subprocess, os, concurrent.futures as cf, io
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); pids = sorted(sk[sk.season >= 2015].pid.unique())
KEEP = ['playerId', 'season', 'gameId', 'gameDate', 'situation', 'icetime', 'I_F_xGoals', 'I_F_goals', 'I_F_shotsOnGoal', 'I_F_shotAttempts',
        'I_F_highDangerShots', 'I_F_primaryAssists', 'I_F_secondaryAssists', 'I_F_oZoneShiftStarts', 'I_F_dZoneShiftStarts',
        'OnIce_F_xGoals', 'OnIce_A_xGoals', 'OnIce_F_goals', 'OnIce_A_goals', 'OnIce_F_shotAttempts', 'OnIce_A_shotAttempts',
        'OffIce_F_xGoals', 'OffIce_A_xGoals']
def one(p):
    f = f'/home/claude/lab/mp/{p}.pkl'
    if os.path.exists(f): return 'skip'
    r = subprocess.run(['curl', '-sS', '-m', '90', f'https://moneypuck.com/moneypuck/playerData/careers/gameByGame/regular/skaters/{p}.csv'], capture_output=True)
    if r.returncode or not r.stdout.startswith(b'playerId'): return 'miss'
    d = pd.read_csv(io.BytesIO(r.stdout), usecols=lambda c: c in KEEP)
    d[d.situation.isin(['all', '5on4', '5on5'])].to_pickle(f); return 'ok'
with cf.ThreadPoolExecutor(6) as ex: res = list(ex.map(one, pids))
print(len(pids), {k: res.count(k) for k in set(res)})
