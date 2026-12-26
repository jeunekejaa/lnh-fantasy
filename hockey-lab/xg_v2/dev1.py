"""DEV rapide : chasse aux fuites dans NOTRE jeu, puis apport de chaque famille de variables. Entrainement 2015-2017, test 2018."""
import numpy as np, pandas as pd, lightgbm as lgb; from concurrent.futures import ThreadPoolExecutor
from sklearn.metrics import roc_auc_score
from sklearn.tree import DecisionTreeClassifier
import feat as f
s=f.load(range(2015,2019)); tr,te=s[s.season<2018],s[s.season==2018]; Y=te.goal.values
P=dict(objective='binary',learning_rate=.06,num_leaves=31,min_child_samples=300,feature_fraction=.5,bagging_fraction=.8,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=2,seed=1)
def fit(F): m=lgb.train(P,lgb.Dataset(tr[F],tr.goal),260); return m.predict(te[F]),m
sets={'base':f.BASE,'+sequence':f.BASE+f.SEQ,'+zone':f.BASE+f.ZONE,'+pression':f.BASE+f.PRESS,'+fatigue':f.BASE+f.FAT,'+arena':f.BASE+f.AREN,'tout':f.FULL,'tout sans tstate':[c for c in f.FULL if c!='tstate'],'tout+comptes glace':f.FULL+['nF','nA','nfF','nfA']}
with ThreadPoolExecutor(3) as ex: R=dict(zip(sets,ex.map(fit,sets.values())))
b=f.ll(R['base'][0],Y)
for k,(p,m) in R.items(): d=f.ll(p,Y)-b; g=pd.Series(d).groupby(te.game.values).sum(); print(f'{k:20s} {f.ll(p,Y).mean():.5f} vs base {d.mean():+.5f} ±{1.96*g.std()*len(g)**.5/len(Y):.5f} AUC {roc_auc_score(Y,p):.4f} somme {p.sum()/Y.sum():.3f}')
print(pd.Series(R['tout'][1].feature_importance('gain'),f.FULL).sort_values(ascending=False).head(16).round(0).to_string())
n=tr[tr.en==0]; X=n[[c for c in f.FULL if c!='type']].astype('float32').fillna(-99); t=DecisionTreeClassifier(max_leaf_nodes=60,min_samples_leaf=60).fit(X,n.goal); l=t.apply(X); q=n.goal.groupby(l).agg(['size','mean']).sort_values('mean',ascending=False).head(5); print('feuilles les plus "sures" (filet garde) : >60 % = fuite probable\n',q.round(3).to_string())
