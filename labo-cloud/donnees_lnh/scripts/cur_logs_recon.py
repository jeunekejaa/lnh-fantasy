"""Equivalent de fetch_cur_logs.py (l'API stats refuse les requetes) : /home/claude/lab/tx/cur_logs.pkl tire de sk.pkl (saison 2026-27).
Memes colonnes ; hit_pg / blk_pg = moyennes de saison du joueur, comme l'original."""
import pandas as pd
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); s = sk[sk.season == 2026].copy()
m = s.groupby('pid')[['hit', 'blk']].mean()
G = pd.DataFrame(dict(pid=s.pid, name=s.name, pos=s.positionCode, gameDate=pd.to_datetime(s.gameDate), goals=s.g, assists=s.a,
                      powerPlayPoints=s.ppp, shorthandedPoints=s.shp, shots=s.sog,
                      toi=[f'{int(t)//60:02d}:{int(t)%60:02d}' for t in s.toi]))
G['hit_pg'] = G.pid.map(m.hit); G['blk_pg'] = G.pid.map(m.blk)
G['fp'] = 3*G.goals + 2*G.assists + .5*G.powerPlayPoints + .5*G.shorthandedPoints + .2*G.shots + .2*G.hit_pg + .4*G.blk_pg
G.reset_index(drop=True).to_pickle('/home/claude/lab/tx/cur_logs.pkl')
print(G.pid.nunique(), 'patineurs ·', len(G), 'matchs · dernier match', G.gameDate.max().date())
