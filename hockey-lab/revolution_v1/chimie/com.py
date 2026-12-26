"""Segments a 5 contre 5. batir(y) : un segment = periode ou les 10 patineurs ne changent pas. S : game debut dur diff(locale) zone(-1/0/1 pour la locale, 25 s apres une mise au jeu) per h0..h4 a0..a4.
M[seg, joueur 0-9, geste] : gestes individuels (tirs non bloques, xg, revirement, vol, penalite)."""
import numpy as np,pandas as pd,pathlib,sys
R=pathlib.Path(__file__).resolve().parents[2]; E=R/'lab/revolution_v1'; O=E/'chimie'
Y=['tirs','xg','rev','vol','pen','dist']
def batir(y):
    ev=pd.read_parquet(E/f'ev_{y}.parquet'); pr=pd.read_parquet(E/f'pr_{y}.parquet')
    xg=pd.read_parquet(R/'lab/xg_v2/xg_final.parquet',columns=['season','game','t','team','shooter','xg_cal','dist'],filters=[('season','==',y)])
    H=ev.groupby('game').H.first(); EG=dict(list(ev[ev.typ.isin(['goal','faceoff','giveaway','takeaway','penalty'])].groupby('game'))); XGG=dict(list(xg.groupby('game')))
    S=[];Q=[]; n0=0
    for g,p in pr.groupby('game'):
        if g not in H.index or g not in EG: continue
        h=H[g]; e=EG[g]; a,b,te,pi,G=(p[c].to_numpy() for c in('a','b','team','pid','G'))
        go=e[e.typ=='goal']; fo=e[e.typ=='faceoff']
        T=np.unique(np.concatenate([a,b,go.t.to_numpy()])); s,f=T[:-1],T[1:]
        ids,iv=np.unique(pi,return_inverse=True); on=np.zeros((len(ids),len(T)+1),np.int16)
        np.add.at(on,(iv,np.searchsorted(T,a)),1); np.add.at(on,(iv,np.searchsorted(T,b)),-1); on=on.cumsum(1)[:,:len(s)]>0
        gl=np.zeros(len(ids),bool); gl[iv]=G; hm=np.zeros(len(ids),bool); hm[iv]=te==h
        c=lambda m:on[m].sum(0)
        ok=(c(hm&~gl)==5)&(c(~hm&~gl)==5)&(c(hm&gl)==1)&(c(~hm&gl)==1); j=np.flatnonzero(ok)
        if not len(j): continue
        def five(m):
            w=ids[m]; r,k=np.nonzero(on[m][:,j].T); return w[k].reshape(-1,5)
        hh,aa=five(hm&~gl),five(~hm&~gl)
        gt,gd=go.t.to_numpy(),np.where(go.own==h,1,-1); diff=np.array([gd[gt<=x].sum() for x in s[j]])
        ft=fo.t.to_numpy(); u=np.searchsorted(ft,s[j],side='right')-1; z=fo.zone.map({'O':1,'D':-1}).fillna(0).to_numpy()*np.where(fo.own==h,1,-1)
        u0=np.maximum(u,0); zz=np.where((u>=0)&(s[j]-ft[u0]<25),z[u0],0)
        al=np.concatenate([hh,aa],1); S.append(np.concatenate([np.stack([np.full(len(j),g),s[j],f[j]-s[j],diff,zz,s[j]//1200],1),al],1).astype(np.int64))
        pos=np.full(len(s),-1); pos[j]=np.arange(len(j))
        def att(t,pid,col,val=None):
            k=np.searchsorted(T,t,side='left')-1; m=(k>=0)&(k<len(s)); q=np.where(m,pos[np.where(m,k,0)],-1)
            for i in np.flatnonzero(q>=0):
                w=np.flatnonzero(al[q[i]]==pid[i])
                if len(w): Q.append((n0+q[i],w[0],col,1. if val is None else val[i]))
        x=XGG.get(g)
        if x is not None: att(x.t.to_numpy(),x.shooter.to_numpy(),0); att(x.t.to_numpy(),x.shooter.to_numpy(),1,x.xg_cal.to_numpy()); att(x.t.to_numpy(),x.shooter.to_numpy(),5,x.dist.to_numpy())
        for col,ty in((2,'giveaway'),(3,'takeaway'),(4,'penalty')):
            v=e[e.typ==ty]; att(v.t.to_numpy(),v.p1.to_numpy(),col)
        n0+=len(j)
    S=np.concatenate(S); Q=np.array(Q); M=np.zeros((len(S),10,6),np.float32); np.add.at(M,(Q[:,0].astype(int),Q[:,1].astype(int),Q[:,2].astype(int)),Q[:,3])
    np.savez(O/f'seg_{y}.npz',S=S,M=M); return S,M,len(xg)
def lire(y):
    if not (O/f'seg_{y}.npz').exists(): batir(y)
    z=np.load(O/f'seg_{y}.npz'); return z['S'],z['M']
if __name__=='__main__':
    for y in map(int,sys.argv[1:]):
        S,M,n=batir(y); print(y,len(S),'min/match',round(S[:,2].sum()/60/len(np.unique(S[:,0])),1),'xg5',round(M[...,1].sum()),'tirs',int(M[...,0].sum()),'/',n,flush=True)
