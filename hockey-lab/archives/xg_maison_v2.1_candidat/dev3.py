"""DEV : choix des reglages (tests 2018 et 2019 uniquement). Usage : dev3.py annee"""
import sys, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.metrics import roc_auc_score
import feat as f
y=int(sys.argv[1]); s=f.load(range(2010,y+1)); s['mi']=(s.game%10000)>(s[s.season==y].game%10000).median()
if y==2018:
    z=s[(s.dt0==0)&s.k0.isin([5,6])&(s.en==0)&(s.same0==1)]; z=z.assign(meme=z.pshoot==z.shooter); print('tir precedent a la meme seconde : taux de but\n',z.groupby(['season','meme']).goal.agg(['size','mean']).unstack().round(2).tail(6).to_string())
    for d_ in (1,2,3): q=s[(s.dt0==d_)&s.k0.isin([5,6])&(s.en==0)&(s.same0==1)]; print('  delai',d_,'s:',len(q),round(q.goal.mean(),3))
FUL=[c for c in f.FULL if c!='tstate']; s1=s.copy()
# version prudente : une meme seconde ne se distingue pas d'une seconde
s1['dt0']=s1.dt0.clip(lower=1); s1['v0']=s1.d0/s1.dt0; s1['vang']=s1.dang/s1.dt0
te=s[s.season==y]; Y=te.goal.values; res={}
def go(n,F,dec,leaves,rounds,lr=.05,data=s,extra=None,mcs=300):
    tr=data[data.season<y]
    if extra: tr=pd.concat([tr,data[(data.season==y)&~data.mi]])
    P=dict(objective='binary',learning_rate=lr,num_leaves=leaves,min_child_samples=mcs,feature_fraction=.4,bagging_fraction=.8,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=4,seed=1)
    m=lgb.train(P,lgb.Dataset(tr[F],tr.goal,weight=dec**(y-tr.season)),rounds); p=m.predict(data.loc[te.index,F]); res[n]=p
    b=f.ll(res['ref'],Y); d=f.ll(p,Y)-b; g=pd.Series(d).groupby(te.game.values).sum(); h=te.mi.values
    print(f'{y} {n:26s} {f.ll(p,Y).mean():.5f} vs ref {d.mean():+.5f} ±{1.96*g.std()*len(g)**.5/len(Y):.5f} AUC {roc_auc_score(Y,p):.4f} somme {p.sum()/Y.sum():.3f} | 2e moitie {f.ll(p,Y)[h].mean():.5f} somme {p[h].sum()/Y[h].sum():.3f}',flush=True)
go('ref',FUL,.9,31,400)
go('meme seconde prudente',FUL,.9,31,400,data=s1)
go('sans sequence',[c for c in FUL if c not in f.SEQ],.9,31,400)
go('poids 0,7',FUL,.7,31,400)
go('poids 1',FUL,1,31,400)
go('15 feuilles x800',FUL,.9,15,800)
go('63 feuilles',FUL,.9,63,300)
go('+1re moitie de saison',FUL,.9,31,400,extra=1)
