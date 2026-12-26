import pandas as pd, numpy as np, sys
from sklearn.ensemble import HistGradientBoostingRegressor
L='/home/claude/lab/'; MODE=sys.argv[1] if len(sys.argv)>1 else 'dev'
d=pd.read_pickle(L+'pp_data.pkl'); d=d[d.y_n.notna()].copy()
C=['G','A','A1','A2','ixg','sog','toi','pp','onF','onGF']
F=[p+k+'_pg' for p in ['c_','p_','q_','l_'] for k in C]+['c_gp','p_gp','q_gp','mois']
tests=[2016,2017,2018] if MODE=='dev' else [2021,2022,2023,2024,2025]
K=float(sys.argv[2]) if len(sys.argv)>2 else 30
for y in ['G','A']:
    d['B0_'+y]=d['c_'+y+'_pg']
    num=d['c_'+y]+0.6*d['p_'+y].fillna(0)+0.3*d['q_'+y].fillna(0); den=d.c_gp+0.6*d.p_gp.fillna(0)+0.3*d.q_gp.fillna(0)
    mu=d.groupby('season')['c_'+y].transform('sum')/d.groupby('season').c_gp.transform('sum')
    d['B1_'+y]=(num+K*mu)/(den+K)
    d['M_'+y]=np.nan
for s in tests:
    tr=d[(d.season<s)&(d.season!=2019)]; te=d[d.season==s]
    for y in ['G','A']:
        mdl=HistGradientBoostingRegressor(loss='poisson',max_iter=300,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=40,random_state=0)
        mdl.fit(tr[F],tr['y_'+y]/tr.y_n,sample_weight=tr.y_n)
        d.loc[te.index,'M_'+y]=mdl.predict(te[F])
x=d[d.season.isin(tests)].copy(); n=x.y_n.values
rng=np.random.default_rng(4); u,inv=np.unique(x.pid.values,return_inverse=True)
def ci(v):
    S=np.bincount(inv,v); N=np.bincount(inv); b=[S[i].sum()/N[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(1000))]
    return np.percentile(b,[2.5,97.5])
def pdev(mu,y): mu=np.maximum(mu,1e-6); return 2*(np.where(y>0,y*np.log(np.maximum(y,1e-12)/mu),0)-(y-mu))
print(f'== {MODE} lignes joueur-date {len(x)}  (K={K})')
for y in ['G','A','P']:
    yy=(x.y_G+x.y_A).values if y=='P' else x['y_'+y].values
    res={}
    for mname in ['B0','B1','M']:
        lam=(x[mname+'_G']+x[mname+'_A']).values if y=='P' else x[mname+'_'+y].values
        mu=n*lam; res[mname]=(np.abs(mu-yy),pdev(mu,yy))
    print(f'-- {y} : total sur le reste de la saison (matchs joues connus)')
    for mname in res:
        mae,dv=res[mname]; lo,hi=ci(dv-res['B1'][1])
        print(f'   {mname}: MAE {mae.mean():.3f}  deviance {dv.mean():.4f}  vs B1 {np.mean(dv-res["B1"][1]):+.4f} [{lo:+.4f};{hi:+.4f}]')
x.to_pickle(L+f'pp_pred_{MODE}.pkl')
