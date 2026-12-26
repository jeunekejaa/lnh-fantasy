import pandas as pd, numpy as np, sys
from sklearn.ensemble import HistGradientBoostingRegressor
L='/home/claude/lab/'; MODE=sys.argv[1]; K=float(sys.argv[2]) if len(sys.argv)>2 else 20
d=pd.read_pickle(L+'av_data.pkl'); d['rate']=d.rate.clip(upper=1)
tests=[2016,2017,2018] if MODE=='dev' else [2021,2022,2023,2024,2025]
pg=lambda s: 56 if s==2020 else (70 if s==2019 else 82)
d['pden']=d.season.map(lambda s: pg(s-1)); d['pden2']=d.season.map(lambda s: pg(s-2))
mu=d.groupby('season').apply(lambda t:(t.gp.sum()/t.tgp.sum())).rename('mu'); d=d.join(mu,on='season')
d['D0']=d.rate
d['D1']=((d.gp+0.6*d.prev+0.3*d.prev2+K*d.mu)/(d.tgp+0.6*d.pden+0.3*d.pden2+K)).clip(0,1)
BASE=['rate','prev','prev2','R','tgp','mois']
VAR={'D2 base':BASE,'+ age':BASE+['age'],'+ experience':BASE+['car'],'+ absences recentes':BASE+['pres10','streak'],'+ role (TOI, D)':BASE+['toi','D'],
     'D2 complet':BASE+['age','car','pres10','streak','toi','D']}
for s in tests:
    tr=d[(d.season<s)&(d.season!=2019)]; te=d[d.season==s]
    for nm,F in VAR.items():
        mdl=HistGradientBoostingRegressor(max_iter=300,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=50,random_state=0)
        mdl.fit(tr[F],tr.y/tr.R,sample_weight=tr.R); d.loc[te.index,nm]=np.clip(mdl.predict(te[F]),0.001,0.999)
x=d[d.season.isin(tests)].copy(); y=x.y.values; R=x.R.values
rng=np.random.default_rng(6); u,inv=np.unique(x.pid.values,return_inverse=True)
def ci(v):
    S=np.bincount(inv,v); N=np.bincount(inv); b=[S[i].sum()/N[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(1000))]; return np.percentile(b,[2.5,97.5])
def bdev(p,y,R):
    p=np.clip(p,1e-3,1-1e-3); f=y/R
    return 2*(np.where(y>0,y*np.log(np.maximum(f,1e-12)/p),0)+np.where(R-y>0,(R-y)*np.log(np.maximum(1-f,1e-12)/(1-p)),0))
print(f'== {MODE} lignes {len(x)} (K={K})')
ref=bdev(x.D1.values,y,R)
for nm in ['D0','D1']+list(VAR):
    p=x[nm].values; e=R*p-y; dv=bdev(p,y,R); lo,hi=ci(dv-ref)
    print(f'  {nm:22s} MAE {np.abs(e).mean():.2f}  RMSE {np.sqrt((e**2).mean()):.2f}  biais {e.mean():+.2f}  deviance {dv.mean():.3f}  vs D1 {np.mean(dv-ref):+.3f} [{lo:+.3f};{hi:+.3f}]')
x.to_pickle(L+f'av_pred_{MODE}.pkl')
