"""L'xG publie par MoneyPuck contient-il lui-meme de l'information d'apres le tir ?"""
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.metrics import roc_auc_score
from paths import LAB
d=pd.concat([pd.read_csv(LAB/f'mp_shots/shots_{y}.zip') for y in (2015,2016,2017)],ignore_index=True); d=d[d.isPlayoffGame==0]
h=d.isHomeTeam==1
d['sf']=np.where(h,d.homeSkatersOnIce,d.awaySkatersOnIce); d['sa']=np.where(h,d.awaySkatersOnIce,d.homeSkatersOnIce)
d['penA']=np.where(h,d.awayPenalty1TimeLeft,d.homePenalty1TimeLeft)
pp=d[(d.sf==5)&(d.sa==4)&(d.shotOnEmptyNet==0)]
print('5 contre 4, selon le temps restant de penalite adverse'); print(pp.groupby(pp.penA>0).agg(n=('goal','size'),buts=('goal','mean'),xG_MP=('xGoal','mean')).round(4).to_string())
out={'goal','xGoal','shotID','id','homeTeamWon','event','shooterName','goalieNameForShot','homeTeamCode','awayTeamCode','teamCode','shooterPlayerId','goalieIdForShot','isPlayoffGame','playerNumThatDidEvent','playerNumThatDidLastEvent','xFroze','xPlayContinuedInZone','xPlayContinuedOutsideZone','xPlayStopped','xRebound','xShotWasOnGoal','game_id','season'}
F=[c for c in d.columns if c not in out]
for c in F:
    if not pd.api.types.is_numeric_dtype(d[c]): d[c]=d[c].astype('category')
q=d.xGoal.clip(1e-5,1-1e-5); d['lq']=np.log(q/(1-q)); a=d[d.season<2017]; b=d[d.season==2017]
m=lgb.train(dict(objective='l2',learning_rate=.1,num_leaves=63,min_child_samples=100,feature_fraction=.6,verbose=-1,num_threads=5,seed=1),lgb.Dataset(a[F],a.lq),250)
r=m.predict(b[F]); print('\nimiter le xG de MP avec toutes ses colonnes : R2',round(1-((b.lq-r)**2).mean()/b.lq.var(),4))
print(pd.Series(m.feature_importance('gain'),F).sort_values(ascending=False).head(22).round(0).to_string())
# ce que MP sait et que ses colonnes n'expliquent pas : est-ce lie au but ?
res=b.lq-r; print('\nresidu moyen but / non-but',res[b.goal==1].mean().round(3),res[b.goal==0].mean().round(3),' AUC imitation',round(roc_auc_score(b.goal,r),4),' AUC MP',round(roc_auc_score(b.goal,b.xGoal),4))
for c in ('shotWasOnGoal','shotGoalieFroze','shotGeneratedRebound','shotPlayStopped'): print(c, b[b.goal==0].groupby(c)[['lq']].mean().round(3).T.to_dict('list'), 'residu', res[b.goal==0].groupby(b[c]).mean().round(3).to_dict())
