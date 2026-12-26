"""Diagnostic : MoneyPuck a-t-il deja vu les saisons ou on le juge ? Memes variables, meme tirs, entrainement strictement passe."""
import pandas as pd, numpy as np, lightgbm as lgb, sys, time
from sklearn.metrics import roc_auc_score
from paths import LAB
USE=['season','game_id','isPlayoffGame','goal','xGoal','event','arenaAdjustedShotDistance','shotAngleAdjusted','shotType','shotRebound','shotRush','shotAnglePlusRebound','shotAnglePlusReboundSpeed','shotAngleReboundRoyalRoad','lastEventCategory','distanceFromLastEvent','speedFromLastEvent','timeSinceLastEvent','timeSinceFaceoff','lastEventxCord_adjusted','lastEventyCord_adjusted','xCordAdjusted','yCordAdjusted','shotDistance','offWing','shotOnEmptyNet','homeSkatersOnIce','awaySkatersOnIce','isHomeTeam','period','time','averageRestDifference','defendingTeamAverageTimeOnIce','shootingTeamAverageTimeOnIce','shooterTimeOnIce','playerPositionThatDidEvent','defendingTeamForwardsOnIce','shootingTeamForwardsOnIce','timeDifferenceSinceChange','homePenalty1TimeLeft','awayPenalty1TimeLeft','homeTeamGoals','awayTeamGoals']
d=pd.concat([pd.read_csv(LAB/f'mp_shots/shots_{y}.zip',usecols=USE) for y in range(2007,2020)],ignore_index=True)
h=d.isHomeTeam==1
d['sf']=np.where(h,d.homeSkatersOnIce,d.awaySkatersOnIce); d['sa']=np.where(h,d.awaySkatersOnIce,d.homeSkatersOnIce); d['diff']=np.where(h,1,-1)*(d.homeTeamGoals-d.awayTeamGoals)
for c in ('shotType','lastEventCategory','playerPositionThatDidEvent'): d[c]=d[c].astype('category')
F=[c for c in d.columns if c not in('season','game_id','isPlayoffGame','goal','xGoal','event','homeSkatersOnIce','awaySkatersOnIce','homeTeamGoals','awayTeamGoals')]
P=dict(objective='binary',learning_rate=.05,num_leaves=31,min_child_samples=300,feature_fraction=.5,bagging_fraction=.8,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=7,seed=1)
ll=lambda p,y:-np.mean(np.where(y==1,np.log(np.clip(p,1e-6,1)),np.log(np.clip(1-p,1e-6,1))))
print('saison | nous(passe seul) | nous(saison vue) | MoneyPuck | AUC x3')
for y in (2015,2017,2019):
    te=d[d.season==y]; r=[]
    for tr in (d[d.season<y],d[d.season<=y]):
        m=lgb.train(P,lgb.Dataset(tr[F],tr.goal),400); r.append(m.predict(te[F]))
    r.append(te.xGoal.values); Y=te.goal.values
    print(y,*[f'{ll(p,Y):.5f}' for p in r],*[f'{roc_auc_score(Y,p):.4f}' for p in r],'somme/buts',*[round(p.sum()/Y.sum(),3) for p in r],flush=True)
