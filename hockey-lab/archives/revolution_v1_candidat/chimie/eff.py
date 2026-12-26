"""(a) multiplicateur et (b) etouffeur. Taux du joueur i dans un segment = son propre niveau + effet de chacun de ses 4 coequipiers + effet de ses 5 adversaires + score + zone de depart + domicile + periode. Regression ridge, une saison (ou une moitie) a la fois."""
from com import *
import scipy.sparse as sp
_P=None
def posD():
    global _P
    if _P is None:
        q=pd.concat([pd.read_parquet(R/f'lab/xg_v2/jm_{y}.parquet',columns=['pid','pos']) for y in range(2012,2027) if (R/f'lab/xg_v2/jm_{y}.parquet').exists()]); q=q[q.pos!='G']; _P=(q.pos=='D').groupby(q.pid).mean()>.5
    return _P
OUT=['tirs','xg','qual','proche','rev','vol','pen']
def prep(y):
    S,M=lire(y); d=S[:,2].astype(float); ids,A=np.unique(S[:,6:],return_inverse=True); A=A.reshape(-1,10); isD=posD().reindex(ids).fillna(False).to_numpy(bool); N=len(ids)
    T=np.bincount(A.ravel(),np.repeat(d,10),N); Dm=isD[A]
    
    # arena : les revirements et vols sont notes inegalement ; on corrige par le taux des VISITEURS dans cet arena
    Hm=pd.read_parquet(E/f'ev_{y}.parquet',columns=['game','H']).groupby('game').H.first().reindex(S[:,0]).to_numpy(); M=M.copy(); u,hi=np.unique(Hm,return_inverse=True)
    for k in(2,3): nv=np.bincount(hi,M[:,5:,k].sum(1)); tv=np.bincount(hi,d); l=nv.sum()/tv.sum(); fa=(nv+50)/(tv*l+50); M[...,k]/=fa[hi][:,None]
    def par(v): return np.bincount(A.ravel(),v.ravel(),N)
    sh=par(M[...,0]); pm=lambda num:np.where(isD,num[isD].sum()/sh[isD].sum(),num[~isD].sum()/sh[~isD].sum()); xg=par(M[...,1]); di=par(M[...,5])
    q=(xg+40*pm(xg))/(sh+40); dd=(di+40*pm(di))/(sh+40)
    V=[M[...,0],M[...,1],M[...,1]-q[A]*M[...,0],dd[A]*M[...,0]-M[...,5],M[...,2],M[...,3],M[...,4]]; V=np.stack(V,-1).astype(float)
    ref=np.abs(np.array([V[...,k].sum() for k in range(7)]))/(10*d.sum()); ref[2]=ref[1]; ref[3]=ref[0]*pm(di).mean(); var=np.array([(V[...,k]**2).sum() for k in range(7)])/(10*d.sum())
    for k in range(7):
        r=np.where(isD,par(V[...,k])[isD].sum()/T[isD].sum(),par(V[...,k])[~isD].sum()/T[~isD].sum()); V[...,k]-=r[A]*d[:,None]
    return dict(S=S,A=A,d=d,V=V,ids=ids,isD=isD,N=N,ref=ref,var=var,raw=M)
def ctrl(S,side):
    s=1 if side==0 else -1; df=np.clip(S[:,3]*s,-2,2); z=S[:,4]*s
    return np.stack([np.ones(len(S)),df==-2,df==-1,df==1,df==2,z==1,z==-1,np.full(len(S),side==0),S[:,5]==1,S[:,5]>=2],1).astype(float)
def fit(p,m,ro=.35,rm=.07):
    """renvoie coef[sortie]=(propre, sur coequipiers, sur adversaires) par joueur, en gestes par seconde, et le temps."""
    N=p['N']; A,d,V,S=p['A'][m],p['d'][m],p['V'][m],p['S'][m]; n=len(d); rr=np.repeat(np.arange(n),5); P=[sp.csr_matrix((np.ones(5*n),(rr,A[:,5*k:5*k+5].ravel())),(n,N)) for k in(0,1)]; W=sp.diags(d)
    c=10; G=np.zeros((3*N+c,)*2); B=np.zeros((3*N+c,V.shape[2])); o,mt,op,zc=slice(0,N),slice(N,2*N),slice(2*N,3*N),slice(3*N,None)
    for k in(0,1):
        a,b=P[k],P[1-k]; aW=(a.T@W).tocsr(); bW=(b.T@W).tocsr(); C=(aW@a).toarray(); K=(aW@b).toarray(); D2=(bW@b).toarray(); t=np.diag(np.diag(C)); Z=ctrl(S,k); aZ,bZ=aW@Z,bW@Z; Yk=V[:,5*k:5*k+5]; ys=Yk.sum(1); yo=np.stack([np.bincount(A[:,5*k:5*k+5].ravel(),Yk[...,j].ravel(),N) for j in range(V.shape[2])],1)
        G[o,o]+=t; G[o,mt]+=C-t; G[o,op]+=K; G[o,zc]+=aZ; G[mt,mt]+=3*C+t; G[mt,op]+=4*K; G[mt,zc]+=4*aZ; G[op,op]+=5*D2; G[op,zc]+=5*bZ; G[zc,zc]+=5*Z.T@(d[:,None]*Z); B[o]+=yo; B[mt]+=a.T@ys-yo; B[op]+=b.T@ys; B[zc]+=Z.T@ys
    G=np.triu(G)+np.triu(G,1).T; T=np.diag(G)[:N].copy(); out=np.zeros_like(B); lam0=p['var']/p['ref']**2
    for l in np.unique(np.round(lam0,0)):
        J=np.flatnonzero(np.round(lam0,0)==l); r=np.concatenate([np.full(N,l/ro**2),np.full(2*N,l/rm**2),np.full(c,1e-3)]); H=G.copy(); H[np.diag_indices_from(H)]+=r; out[:,J]=np.linalg.solve(H,B[:,J])
    return out,T
def wc(a,b,w):
    a=a-np.average(a,weights=w); b=b-np.average(b,weights=w); return (w*a*b).sum()/np.sqrt((w*a*a).sum()*(w*b*b).sum())
if __name__=='__main__':
    import time
    L=[]; full={}
    for y in map(int,sys.argv[1:]):
        t0=time.time(); p=prep(y); g=p['S'][:,0]%2==0; a,Ta=fit(p,g); b,Tb=fit(p,~g); f,T=fit(p,np.ones(len(g),bool)); N=p['N']; w=np.minimum(Ta,Tb); w=np.where(w>12000,w,0)
        pd.DataFrame(np.concatenate([f[k*N:(k+1)*N] for k in range(3)],1),index=pd.Index(p['ids'],name='pid'),columns=[f'{e}_{o}' for e in('own','mate','opp') for o in OUT]).assign(T=T,isD=p['isD']).to_parquet(O/f'eff_{y}.parquet')
        for k,e in enumerate(('own','mate','opp')):
            for j,o in enumerate(OUT):
                u,v=a[k*N:(k+1)*N,j],b[k*N:(k+1)*N,j]; r=[wc(u,v,w*(p['isD']==q)) for q in(0,1)]; L.append((y,e,o,*r,np.std(f[k*N:(k+1)*N,j][T>30000])/p['ref'][j]))
        print(y,N,round(time.time()-t0,1),flush=True)
    L=pd.DataFrame(L,columns='y e o att def sd_rel'.split()); L.to_csv(O/'moities.csv',index=False); print(L.groupby(['e','o'],sort=False)[['att','def','sd_rel']].mean().round(3).to_string())
