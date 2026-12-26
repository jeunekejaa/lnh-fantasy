# Construit le jeu de données des matchs : force des équipes AVANT chaque match (sans fuite)
import pandas as pd, numpy as np
L='/home/claude/lab/'
tg=pd.read_pickle(L+'tg.pkl'); gl=pd.read_pickle(L+'gl.pkl'); m=pd.read_pickle(L+'mpg_games.pkl')
m=m[m.situation=='all']
# xG contre par équipe-match (somme des gardiens), buts contre
xa=m.groupby(['gameId','playerTeam']).agg(xga=('xGoals','sum'),ga_mp=('goals','sum')).reset_index().rename(columns={'playerTeam':'team'})
# gardien : xG et buts par gardien-match (pour GSAx)
gm=m[['playerId','gameId','playerTeam','xGoals','goals','icetime']].rename(columns={'playerId':'gid','playerTeam':'team'})
t=tg[(tg.gameId.astype(str).str[4:6]=='02')].copy()
t['gameId']=t.gameId.astype(int); xa['gameId']=xa.gameId.astype(int)
t=t.merge(xa[['gameId','team','xga']],on=['gameId','team'],how='left')
o=t[['gameId','team','xga']].rename(columns={'team':'opp','xga':'xgf'})
t=t.merge(o,on=['gameId','opp'],how='left')
t=t.sort_values(['date','gameId']).reset_index(drop=True)
# starter = gardien avec gamesStarted==1
st=gl[gl.gamesStarted==1][['gameId','team','gid']].copy(); st['gameId']=st.gameId.astype(int)
t=t.merge(st.drop_duplicates(['gameId','team']),on=['gameId','team'],how='left')
print('rows',len(t),'xg missing',t.xgf.isna().mean().round(3),'starter missing',t.gid.isna().mean().round(3))
t.to_pickle(L+'gm_base.pkl'); gm.to_pickle(L+'gm_goalie.pkl')
