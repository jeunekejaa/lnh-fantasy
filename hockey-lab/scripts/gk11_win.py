import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
L='/home/claude/lab/'
d=pd.read_pickle(L+'gm_pred.pkl'); f=pd.read_pickle(L+'lu_feat.pkl'); c=pd.read_pickle(L+'gk11_cands.pkl')
fh=f.add_prefix('h_').rename(columns={'h_gameId':'gameId','h_team':'home'}); fa=f.add_prefix('v_').rename(columns={'v_gameId':'gameId','v_team':'away'})
d=d.merge(fh,on=['gameId','home']).merge(fa,on=['gameId','away']).reset_index(drop=True)
for k in ['xgd','cre','dfa']: d['ed_'+k]=d['h_e_'+k]-d['v_e_'+k]
V2=['d_xg','d_g','d_gsax','b2b_h','b2b_a','rest_d','ed_cre','ed_dfa','ed_xgd']; ig=V2.index('d_gsax')
c=c.dropna(subset=['p']); cg={k:v[['gs','p']].values for k,v in c.groupby(['gameId','team'])}
for col in ['P21','Pmix','Ptop']: d[col]=np.nan
for s in range(2016,2027):
    tr=d[(d.season<s)&(d.season>=2015)]; te=d[d.season==s]
    mdl=LogisticRegression(C=10,max_iter=1000).fit(tr[V2],tr.win)
    d.loc[te.index,'P21']=mdl.predict_proba(te[V2])[:,1]
    X=te[V2].values; w=mdl.coef_[0]; b0=mdl.intercept_[0]
    base=X@w+b0-X[:,ig]*w[ig]
    pm=[];pt=[]
    for i,r in enumerate(te[['gameId','home','away']].itertuples(index=False)):
        H=cg.get((r.gameId,r.home)); A=cg.get((r.gameId,r.away))
        if H is None or A is None: pm.append(np.nan); pt.append(np.nan); continue
        z=base[i]+w[ig]*(H[:,0][:,None]-A[:,0][None,:]); P=1/(1+np.exp(-z))
        pm.append(float((H[:,1][:,None]*A[:,1][None,:]*P).sum()))
        pt.append(float(P[H[:,1].argmax(),A[:,1].argmax()]))
    d.loc[te.index,'Pmix']=pm; d.loc[te.index,'Ptop']=pt
d=d[d.season>=2016].dropna(subset=['Pmix'])
rng=np.random.default_rng(5)
def cmp(x,a,bcol):
    y=x.win.values; db=(x[a]-y)**2-(x[bcol]-y)**2; u,inv=np.unique(x.date.values,return_inverse=True)
    S=np.bincount(inv,db); N=np.bincount(inv)
    bs=[S[i].sum()/N[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(2000))]
    lo,hi=np.percentile(bs,[2.5,97.5]); return f"{db.mean():+.5f} [{lo:+.5f};{hi:+.5f}]"
for nm,x in [('DEV 2016-2019',d[d.season<=2019]),('2020-2026 (avec cotes)',d[(d.season>=2020)&d.p_mkt.notna()])]:
    y=x.win.values; br=lambda c_: np.mean((x[c_]-y)**2)
    print(f"== {nm}  n={len(x)}")
    print(f"  V2.1 gardien reel       {br('P21'):.4f}")
    print(f"  V2.2 melange 11 h       {br('Pmix'):.4f}  vs V2.1 {cmp(x,'Pmix','P21')}  vs plus probable {cmp(x,'Pmix','Ptop')}")
    print(f"  V2.2b plus probable     {br('Ptop'):.4f}  vs V2.1 {cmp(x,'Ptop','P21')}")
    if 'avec' in nm:
        print(f"  marche (fermeture)      {br('p_mkt'):.4f}  | V2.2 melange vs marche {cmp(x,'Pmix','p_mkt')} | V2.1 vs marche {cmp(x,'P21','p_mkt')}")
d.to_pickle(L+'gk11_pred.pkl')
