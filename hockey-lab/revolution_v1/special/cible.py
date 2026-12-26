"""Cible du desavantage + banc. 2016-2019 (lignes ; cible = saison suivante, comme banc.py)."""
import sys,pathlib; H1=pathlib.Path(__file__).resolve().parent; sys.path[:0]=[str(H1),str(H1.parent)]
import banc; from banc import juge,D,T,key,cw,co; from mesure import *; import pandas as pd,numpy as np
MIN=3600
j17=pd.read_parquet(R/'lab/xg_v2/jm_2017.parquet').groupby('pid').toi.sum(); d6=D[D.season==2016].set_index('pid'); print('alignement : n_toi des lignes 2016 contre jm_2017',round(d6.n_toi.corr(j17),4))
def rel(b,p='dn'):
    ok=(b[p+'_sec']>MIN)&(b[p+'_Tsec']-b[p+'_sec']>MIN); return {c:(-(b[f'{p}_{c}']/b[p+'_sec']-(b[f'{p}_T{c}']-b[f'{p}_{c}'])/(b[p+'_Tsec']-b[p+'_sec']))*3600).where(ok) for c in('tir','xg')},b[p+'_sec']
BR={y:brut(y) for y in range(2015,2021)}
def pose():
    N_=pd.concat(BR.values()).reset_index(); N_['season']-=1; N_=N_.set_index(['pid','season']); v,s=rel(N_)
    for c in v: T['dn_'+c]=(pd.Series(v[c].reindex(key).values,D.index),pd.Series(s.reindex(key).values,D.index),MIN,1)
pose()
def temoin(M,noms):
    X0=banc.XT; banc.XT=pd.concat([X0]+[banc._col(M[c]).rename('tem_'+c) for c in noms],axis=1); return X0
def iso55(y,lam=15000.):   # tirs contre a 5 contre 5, copie de rondelle/controle2.py (iso_tirs)
    D_=[(np.load(O/f'st_{y-i}.npz'),np.load(O/f'tirs_{y-i}.npz')['c'].astype(float),.5**i) for i in(0,1,2) if y-i>=2010]; ids=np.unique(np.concatenate([z['pid'] for z,_,_ in D_])); n=len(ids); A=np.zeros((2*n+3,)*2); b=np.zeros(2*n+3)
    for z,c_,p in D_:
        r=z['r']; c=np.searchsorted(ids,z['pid']); h=z['h']; mz=z['mz'].astype(float); N=len(c_); w=z['Y'][:,5].astype(float)
        for dl,e,zz in((True,c_[:,1],-mz),(False,c_[:,0],mz)): V=sp.hstack([sp.csr_matrix((np.ones(len(r)),(r,np.where(h==dl,c,c+n))),(N,2*n)),sp.csr_matrix(np.c_[zz>0,zz!=0,np.ones(N)].astype(float))]).tocsr(); A+=p*(V.T@V.multiply(w[:,None]).tocsr()).toarray(); b+=p*(V.T@e)
    s=np.linalg.solve(A+np.diag(np.r_[np.full(2*n,lam),np.full(3,1e-3)]),b); return pd.DataFrame(dict(def55=-s[:n],off55=s[n:2*n]),index=pd.MultiIndex.from_arrays([ids,np.full(n,y)],names=['pid','season']))
def I55():
    f=LS/'iso55.parquet'
    if not f.exists(): pd.concat([iso55(y) for y in range(2014,2020)]).to_parquet(f)
    return pd.read_parquet(f)
CD=('dn_tir','dn_xg')
