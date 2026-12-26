import numpy as np, pandas as pd; from paths import LAB,OUT; from feat import ll
S=pd.read_parquet(OUT/'xg_final.parquet'); k=['game','t','shooter','goal']
def mp(y):
    m=pd.read_csv(LAB/f'mp_shots/shots_{y}.zip',usecols=['game_id','isPlayoffGame','time','shooterPlayerId','goal','xGoal']); m=m[m.isPlayoffGame==0]; return pd.DataFrame(dict(game=y*1000000+m.game_id,t=m.time,shooter=m.shooterPlayerId.fillna(0).astype('int64'),goal=m.goal.astype(int),mp=m.xGoal)).drop_duplicates(k,keep=False)
pairs=lambda ys,s=S:s[s.season.isin(ys)].drop_duplicates(k,keep=False).merge(pd.concat(map(mp,ys)),on=k)
