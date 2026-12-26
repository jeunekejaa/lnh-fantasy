"""(c) La chimie. Modele additif d'equipe (xG et tirs du groupe = somme des 5 en attaque + somme des 5 en defense adverse + contexte), puis reste de chaque duo quand il joue ensemble. Stabilite entre moities, comparee a un monde SIMULE sans chimie et a un monde simule avec une chimie connue : ainsi le talent mal retire ne passe pas pour de la chimie."""
from eff import *
def base(y):
    p=prep(y); S,A,d,M,N=p['S'],p['A'],p['d'],p['raw'],p['N']; n=len(d); r=np.repeat(np.arange(n),5); P=[sp.csr_matrix((np.ones(5*n),(r,A[:,5*k:5*k+5].ravel())),(n,N)) for k in(0,1)]
    p['X']=sp.vstack([sp.hstack([P[k],P[1-k],sp.csr_matrix(ctrl(S,k))]) for k in(0,1)]).tocsr(); p['w']=np.tile(d,2)
    p['Y']=np.stack([np.concatenate([M[:,5*k:5*k+5,j].sum(1) for k in(0,1)]) for j in(0,1)],1).astype(float); p['g']=np.tile(S[:,0],2)
    # duos : i<j meme equipe
    I,J=np.triu_indices(5,1); a=np.concatenate([A[:,:5],A[:,5:]]); a=np.sort(a,1); b=np.concatenate([np.sort(A[:,5:],1),np.sort(A[:,:5],1)]); p['pc']=(a[:,I]*N+a[:,J]).astype(np.int64); u,iv=np.unique(p['pc'],return_inverse=True); iv=iv.reshape(-1,10); T=np.bincount(iv.ravel(),np.repeat(p['w'],10))
    ty=p['isD'][u//N].astype(int)+p['isD'][u%N].astype(int); keep=T>=3600; p.update(u=u,iv=iv,T2=T,ty=ty,keep=keep); return p
import os; SX=os.environ.get('SDM','1'); SD=float(os.environ.get('SDM','1'))*np.array([[2.5,2.5],[.20,.20]])  # ecart-type a priori par joueur, tirs/60 et xG/60 (large expres)
def gram(p,m): X=p['X'][m]; W=sp.diags(p['w'][m]); return (X.T@W@X).toarray()
def regr(p,m,Y,G=None):
    X=p['X'][m]; N=p['N']; G=gram(p,m) if G is None else G; B=X.T@Y[m]; out=np.zeros_like(B)
    for j in(0,1):
        v=(Y[m,j]**2).sum()/p['w'][m].sum(); H=G.copy(); q=np.arange(2*N); H[q,q]+=v/(SD[j,0]/3600)**2; H[np.diag_indices_from(H)]+=1e-6; out[:,j]=np.linalg.solve(H,B[:,j])
    return out
def reste(p,m,Y,G=None):
    b=regr(p,m,Y,G); e=np.zeros_like(Y); e[m]=Y[m]-(p['X'][m]@b)*p['w'][m][:,None]; K=len(p['u']); t=np.bincount(p['iv'][m].ravel(),np.repeat(p['w'][m],10),K)
    return np.stack([np.bincount(p['iv'][m].ravel(),np.repeat(e[m,j],10),K) for j in(0,1)],1),t,b
def stat(ra,ta,rb,tb,sel):
    s=sel&(ta>1800)&(tb>1800); w=np.minimum(ta,tb)[s]; a,b=ra[s]/ta[s][:,None]*3600,rb[s]/tb[s][:,None]*3600; return a,b,w
def simul(p,b,rng,s=0.,f=1.4):
    """f : les coefficients ridge sont trop petits, on les gonfle pour que le monde simule ait un talent realiste."""
    N=p['N']; c=b.copy(); c[:2*N]*=f; c[2*N:]=b[2*N:]; mu=np.maximum(p['X']@c[:,0],3e-3); mx=np.maximum(p['X']@c[:,1],1e-4); K=len(p['u']); de=rng.normal(0,s,K); de[p['ty']==1]=0
    q=p['q']; xb=q.mean(); q2=mx/mu/xb; mu=np.maximum(mu+de[p['iv']].sum(1)/3600/xb,1e-3); n=rng.poisson(mu*p['w']); r=np.repeat(np.arange(len(n)),n); x=np.bincount(r,rng.choice(q,len(r)),len(n))*q2; return np.stack([n,x],1).astype(float)
if __name__=='__main__':
    import time
    rng=np.random.default_rng(3); L=[]; AL=[]; SIM=[]
    for y in map(int,sys.argv[1:]):
        t0=time.time(); p=base(y); xx=p['raw'][...,1][p['raw'][...,0]==1]; p['q']=xx; g=p['g']; med=np.median(np.unique(g)); al=np.ones(len(g),bool)
        cuts={'pairs':g%2==0,'saison':g<=med}; Gs={k:(gram(p,m),gram(p,~m)) for k,m in cuts.items()}; Rf,Tf,bf=reste(p,al,p['Y'],Gs['pairs'][0]+Gs['pairs'][1])
        AL.append(pd.DataFrame(dict(y=y,i=p['ids'][p['u']//p['N']],j=p['ids'][p['u']%p['N']],ty=p['ty'],T=Tf,r0=Rf[:,0],r1=Rf[:,1]))[Tf>=1800])
        N=p['N']; big=np.diag(Gs['pairs'][0]+Gs['pairs'][1])[:N]>30000; big=np.tile(big,2); sd=lambda b:b[:2*N][big].std(0); F=1.4
        for _ in range(3): bs=regr(p,al,simul(p,bf,rng,0.,F),Gs['pairs'][0]+Gs['pairs'][1]); F=F*(sd(bf)/sd(bs))**1.3
        print('gonflage',F.round(2),end=' ')
        def go(Y,lab,ks=('pairs','saison')):
            for k in ks:
                m=cuts[k]; ra,ta,_=reste(p,m,Y,Gs[k][0]); rb,tb,_=reste(p,~m,Y,Gs[k][1])
                for t in(0,2):
                    a,b,w=stat(ra,ta,rb,tb,p['ty']==t)
                    for j in(0,1):
                        A0,B0=a[:,j]-np.average(a[:,j],weights=w),b[:,j]-np.average(b[:,j],weights=w); L.append((y,lab,k,t,j,(w*A0*B0).sum(),w.sum(),(w*A0**2).sum(),(w*B0**2).sum(),len(w)))
                        if lab=='vrai' and j==1: SIM.append(pd.DataFrame(dict(y=y,k=k,t=t,a=A0,b=B0,w=w)))
        go(p['Y'],'vrai')
        for r in range(2):
            go(simul(p,bf,rng,0.,F),'nul'); go(simul(p,bf,rng,.3,F),'chimie.3')
        print(y,round(time.time()-t0,1),flush=True)
    L=pd.DataFrame(L,columns='y lab k t j c w va vb n'.split()); L.to_csv(O/f'duo_moities{SX}.csv',index=False); pd.concat(AL).to_parquet(O/f'duos{SX}.parquet'); pd.concat(SIM).to_parquet(O/f'duo_ab{SX}.parquet')
    q=L.groupby(['t','j','k','lab'])[['c','w','va','vb','n']].sum(); q['cov']=q.c/q.w; q['corr']=q.c/np.sqrt(q.va*q.vb); print(q[['cov','corr','n']].round(5).to_string())
