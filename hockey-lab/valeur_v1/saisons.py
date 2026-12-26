"""Composantes par saison, selon la recette PUBLIEE par HockeyStats (hockeystats.com/methodology/war), avec NOS donnees LNH et NOTRE xG. Aucune donnee HockeyStats.
RAPM par saison avec memoire de la saison d'avant (« daisy chain »), AN et DN separes, punitions, tir = buts - buts attendus sans rapprochement de la moyenne."""
import numpy as np,pandas as pd,scipy.sparse as sp,time; from scipy.linalg import cho_factor,cho_solve; from paths import *
Y=range(2012,2027); H=[f'h{i}' for i in range(6)]; A=[f'a{i}' for i in range(6)]
def rapm(z,mode,lams,rhos,prior):
    h,a=z[H].to_numpy(),z[A].to_numpy(); ds=z.dif.clip(-2,2).to_numpy(); d=z.dur.to_numpy(float); xh,xa=z.xh.to_numpy(),z.xa.to_numpy()
    if mode=='ev': att,dfn=np.r_[h,a],np.r_[a,h]; hm=np.r_[np.ones(len(z)),np.zeros(len(z))]; s=np.r_[ds,-ds]; w=np.r_[d,d]; y=np.r_[xh,xa]*3600/w
    else: m=(z.nh>z.na).to_numpy(); att=np.where(m[:,None],h,a); dfn=np.where(m[:,None],a,h); hm=m*1.; s=np.where(m,ds,-ds); w=d; y=np.where(m,xh,xa)*3600/w
    ids=np.unique(np.r_[att.ravel(),dfn.ravel()]); ids=ids[ids>0]; p=len(ids); I=[];K=[]
    for M,o in((att,0),(dfn,p)): r,c=np.nonzero(M>0); I.append(r); K.append(np.searchsorted(ids,M[r,c])+o)
    n=len(y); X=sp.csr_matrix((np.ones(sum(map(len,I))),(np.concatenate(I),np.concatenate(K))),shape=(n,2*p)); C=np.c_[np.ones(n),hm,s==-2,s==-1,s==1,s==2]; nb=(att>0).sum(1),(dfn>0).sum(1); C=np.c_[C,nb[0]==3,nb[0]==4,nb[1]==3] ; X=sp.hstack([X,sp.csr_matrix(C.astype(float))]).tocsr()
    W=X.multiply(w[:,None]).tocsr(); G=(X.T@W).toarray(); b0=W.T@y; R={}
    for l in lams:
        P=G.copy(); k=np.arange(2*p); P[k,k]+=l; k=np.arange(2*p,len(P)); P[k,k]+=100; F=cho_factor(P)
        for r in rhos:
            b=np.zeros(len(P)); q=prior.get((l,r))
            if q is not None and r>0: b[:p]=r*q.o.reindex(ids).fillna(0); b[p:2*p]=r*q.d.reindex(ids).fillna(0)
            s_=b+cho_solve(F,b0-G@b); R[l,r]=pd.DataFrame(dict(o=s_[:p],d=s_[p:2*p]),index=ids)
    return R
if __name__=='__main__':
    t0=time.time(); pe,pp={},{}; L=[]; LE,LP,RH=[30e3,60e3,120e3],[10e3,20e3],[0.,.35,.7]
    X=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','shooter','goal','xg_cal','sk_for','sk_ag','en']); X=X[X.en==0]; X['m']=np.sign(X.sk_for-X.sk_ag).map({0:'ev',1:'pp',-1:'pk'}); X['x']=X.goal-X.xg_cal
    for y in Y:
        S=pd.read_parquet(MV/f'seq_{y}.parquet'); S=S[(S.gh==1)&(S.ga==1)&(S.dur>0)]; pe=rapm(S[(S.nh==S.na)&S.nh.between(3,5)],'ev',LE,RH,pe); pp=rapm(S[(S.nh!=S.na)&S.nh.between(3,5)&S.na.between(3,5)],'pp',LP,RH,pp)
        j=pd.read_parquet(XG/f'jm_{y}.parquet'); j=j[j.pos!='G']; j['D']=j.pos.eq('D')*1; g=j.groupby('pid').agg(gp=('toi','size'),toi=('toi','sum'),ev=('toi_ev','sum'),pp=('toi_pp','sum'),sh=('toi_sh','sum'),D=('D','last'))
        x=X[X.season==y].groupby(['shooter','m']).agg(gax=('x','sum'),ix=('xg_cal','sum')).unstack(fill_value=0); x.columns=[f'{a}_{b}' for a,b in x]; g=g.join(x)
        n=pd.read_parquet(MV/f'pen_{y}.parquet'); g=g.join(n.groupby('com').size().rename('pc')).join(n.groupby('drw').size().rename('pd'))
        for (l,r),q in pe.items(): g=g.join(q.add_prefix(f'ev|{l:.0f}|{r}|'))
        for (l,r),q in pp.items(): g=g.join(q.add_prefix(f'pp|{l:.0f}|{r}|'))
        L.append(g.fillna(0).assign(season=y).rename_axis('pid').reset_index()); print(y,len(g),f'{time.time()-t0:.0f}s',flush=True)
    pd.concat(L,ignore_index=True).to_parquet(OUT/'saisons.parquet')