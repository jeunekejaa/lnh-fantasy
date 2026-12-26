"""DEV v2.1 : type inconnu neutralise (jamais une categorie), derive. Test sur une saison ; 2026 n'est PAS lu ici. Usage : dev_v21.py annee"""
import sys, numpy as np, pandas as pd, lightgbm as lgb; from sklearn.metrics import roc_auc_score
import feat as f; from explore_lib import mp
y=int(sys.argv[1]); s=f.load(range(2014,y+1)); s['type']=s.type.astype(str).replace('inconnu',np.nan).astype('category'); s['type']=s.type.fillna('wrist')
F=[c for c in f.FULL if c!='tstate']; a=s.copy(); a['dt0']=a.dt0.clip(lower=1); a['v0']=a.d0/a.dt0; a['vang']=a.dang/a.dt0; te=s[s.season==y]; Y=te.goal.values; g=((te.en==0)&(te.own_en==0)&(te.sk_for==5)&(te.sk_ag==5)).values; ref=None
def go(n,d,dec,first=2014,F=F):
    global ref
    tr=d[(d.season<y)&(d.season>=first)]; P=dict(objective='binary',learning_rate=.05,num_leaves=31,min_child_samples=300,feature_fraction=.4,bagging_fraction=.8,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=4,seed=1)
    p=lgb.train(P,lgb.Dataset(tr[F],tr.goal,weight=dec**(y-1-tr.season)),350).predict(d.loc[te.index,F]); e=f.ll(p,Y); ref=e if ref is None else ref; q=te.dt0.values<=1
    print(f'{y} {n:32s} tout {e.mean():.5f} ({(e-ref).mean():+.5f}) 5c5 {e[g].mean():.5f} AUC5c5 {roc_auc_score(Y[g],p[g]):.4f} | <=1s predit {p[q].mean():.3f} reel {Y[q].mean():.3f}',flush=True)
G=F+['season']
if len(sys.argv)<3: go('poids 0,5',a,.5); go('poids 0,3',a,.3); go('0 s distinct, poids 0,3',s,.3); go('saison en variable, poids 0,9',a,.9,F=G)
else: go('poids 0,5',a,.5); go('saison en var., poids 0,5',a,.5,F=G); go('saison en var., 0,5, 0 s dist.',s,.5,F=G); go('depuis 2022, poids 0,8',a,.8,first=2022)