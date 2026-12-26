"""EXPLORATOIRE (apres la confirmation, ne change aucun choix) : d'ou vient l'avance de MoneyPuck en 2026-27 ? + controle des tables."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from paths import LAB,OUT,ROOT; from feat import ll
S=pd.read_parquet(OUT/'xg_final.parquet'); k=['game','t','shooter','goal']; lo=lambda p:np.log(np.clip(p,1e-5,1-1e-5)/(1-np.clip(p,1e-5,1-1e-5)))
def pair(y):
    m=pd.read_csv(LAB/f'mp_shots/shots_{y}.zip'); m=m[m.isPlayoffGame==0]; m=m.assign(game=y*1000000+m.game_id,t=m.time,shooter=m.shooterPlayerId.fillna(0).astype('int64'),mp=m.xGoal); m['goal']=m.goal.astype(int)
    z=S[S.season==y].drop_duplicates(k,keep=False).merge(m.drop_duplicates(k,keep=False)[k+['mp','timeSinceLastEvent','shotGeneratedRebound','shotGoalieFroze']],on=k); return z[(z.en==0)&(z.own_en==0)&(z.sk_for==5)&(z.sk_ag==5)].assign(d=lambda q:ll(q.xg_cal,q.goal)-ll(q.mp,q.goal))
def L(z,g,n): r=z.groupby(g,observed=True).agg(n=('d','size'),ecart=('d','mean'),et=('d','sem'),buts=('goal','mean'),nous=('xg_cal','mean'),mp=('mp','mean')).round(4); print('\n'+n+' (ecart >0 : MP meilleur)'); print(r.to_string())
z=pair(2026); L(z,pd.qcut(z.game,6,labels=False),'sixiemes de saison'); L(z,'type','type'); L(z,pd.cut(z.dist,[0,10,20,35,60,200]),'distance'); L(z,'reb','rebond'); L(z,pd.cut(z.dt0,[0,1,2,3,5,10,200]),'delai depuis action precedente')
for y in(2025,2026):
    q=pair(y) if y!=2026 else z; h=q.game<q.game.median(); X=np.c_[lo(q.xg_cal),lo(q.mp)]; m=LogisticRegression(C=100).fit(X[h],q.goal[h]); p=m.predict_proba(X[~h])[:,1]; Y=q.goal[~h]; print(y,'melange coef nous/MP',m.coef_.round(2),'| 2e moitie : nous',ll(q.xg_cal[~h],Y).mean().round(5),'MP',ll(q.mp[~h],Y).mean().round(5),'melange',ll(p,Y).mean().round(5))
j=pd.read_csv(ROOT/'donnees_xg/joueurs.csv',encoding='utf-8-sig'); M=pd.read_pickle(LAB/'mp_games.pkl'); M=M[(M.season==2025)&(M.gameId.astype(str).str[4:6]=='02')].groupby('pid').agg(g=('I_F_goals__all','sum'),toi=('icetime__all','sum'),n=('gameId','nunique')); q=j[j.season==2025].merge(M,on='pid'); print('controle 2025 :',len(q),'joueurs | buts identiques',(q.B==q.g).mean().round(4),'matchs identiques',(q.mj==q.n).mean().round(4),'glace ecart moyen %',(100*(q.toi_x-q.toi_y/60).abs().sum()/(q.toi_y/60).sum()).round(2))
