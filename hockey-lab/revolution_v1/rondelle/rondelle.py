"""LA RONDELLE INVISIBLE : reconstruction par modele a etats caches (HMM), seconde par seconde.
6 etats = zone (bout attaque par la locale +, neutre 0, bout de la locale -) x equipe en possession (loc, vis).
Seconde s = intervalle [s,s+1). Un evenement note a t appartient a s=t-1 ; une mise au jeu a s=t (nouveau depart de la chaine)."""
import pathlib,numpy as np,pandas as pd
R=pathlib.Path(__file__).resolve().parents[2]; L=R/'lab/revolution_v1'; O=L/'rondelle'
Z=np.array([1,1,0,0,-1,-1]); P=np.array([1,-1]*3); MIR=np.array([5,4,3,2,1,0]); TM=3901
TY=['shot','hit','giveaway','takeaway','faceoff','gel','icing','offside','autre']
def sym(t,z,h): return t*6+(z+1)*2+h
NS=len(TY)*6
SMIR=np.array([sym(t,-z,1-h) if t<5 else sym(t,-z,h) for t in range(len(TY)) for z in(-1,0,1) for h in(0,1)])  # miroir locale/visiteur
def charge(y):
    e=pd.read_parquet(L/f'ev_{y}.parquet'); p=pd.read_parquet(L/f'pr_{y}.parquet')
    e=e[(e.t<TM)&(e.per<=4)]; gs=np.sort(p.game.unique()); e=e[e.game.isin(gs)]; gi=np.searchsorted(gs,e.game.values)
    H=e.groupby('game')[['H','A']].first().reindex(gs)
    pi=np.searchsorted(gs,p.game.values); a=np.clip(p.a.values,0,TM); b=np.maximum(np.clip(p.b.values,0,TM),a); ho=p.team.values==H.H.values[pi]; pG=p.G.values
    n={}
    for nm,m in(('sh',ho&~pG),('sa',~ho&~pG),('gh',ho&pG),('ga',~ho&pG)):
        c=np.zeros((TM+1,len(gs)),np.int16); np.add.at(c,(a[m],pi[m]),1); np.add.at(c,(b[m],pi[m]),-1); n[nm]=c.cumsum(0)[:TM]
    fin=np.zeros(len(gs),int); np.maximum.at(fin,pi,b); viv=np.arange(TM)[:,None]<fin
    st=np.where(n['sh']==n['sa'],0,np.where(n['sh']>n['sa'],1,2)).astype(np.int8)
    c5=(n['sh']==5)&(n['sa']==5)&(n['gh']==1)&(n['ga']==1)&viv
    ty=e.typ.values.astype('U20'); x=e.x.values; z=np.where(x>25,1,np.where(x<-25,-1,0)); h=(e.own.values==e.H.values).astype(int); ok=~np.isnan(x)
    S=np.full(len(e),-1); s=e.t.values-1
    m=np.isin(ty,['shot-on-goal','missed-shot','goal'])&ok; S[m]=sym(0,z,h)[m]
    m=(ty=='blocked-shot')&ok; S[m]=sym(0,z,(x>0).astype(int))[m]   # tireur = celui qui attaque ce bout
    for k,t in((1,'hit'),(2,'giveaway'),(3,'takeaway'),(4,'faceoff')): m=(ty==t)&ok; S[m]=sym(k,z,h)[m]
    s=np.where(ty=='faceoff',e.t.values,s)
    f=pd.Series(np.where((ty=='faceoff')&ok,x,np.nan)).groupby(gi).bfill().values; fz=np.where(f>25,1,np.where(f<-25,-1,0)); r=e.reason.fillna('').values.astype('U40'); q=(ty=='stoppage')&~np.isnan(f)
    k=np.where(r=='icing',6,np.where(r=='offside',7,np.where(np.isin(r,['puck-frozen','goalie-stopped-after-sog','puck-in-netting','net-off']),5,8)))
    S[q]=sym(k,fz,1)[q]; m=(S>=0)&(s>=0)&(s<TM)&~(q&(k==8))
    fo=np.zeros((TM,len(gs)),bool); w=(ty=='faceoff')&(e.t.values<TM); fo[e.t.values[w],gi[w]]=True; fo[0]=True
    return dict(y=y,gs=gs,H=H.H.values,A=H.A.values,pi=pi,a=a,b=b,ho=ho,pid=p.pid.values,G=pG,st=st,c5=c5,viv=viv,s=s[m],g=gi[m],S=S[m],fo=fo)
def init():
    Q0=np.full((6,6),.004)
    for i in range(6):
        for j in range(6):
            if P[i]==P[j] and abs(Z[i]-Z[j])==1: Q0[i,j]=.12 if (Z[j]-Z[i])*P[i]>0 else .03
            if Z[i]==Z[j] and P[i]!=P[j]: Q0[i,j]=.06
        Q0[i,i]=0; Q0[i,i]=1-Q0[i].sum()
    B=np.zeros((6,NS))
    for z in(-1,0,1):
        for h in(0,1):
            eq=1 if h else -1; ici=Z==z; a=P==eq
            B[ici&a,sym(0,z,h)]=.03 if z*eq>0 else .001
            for t,x1,x2 in((1,.0015,.004),(2,.002,.0003),(3,.0003,.002),(4,.8,.2)): B[ici&a,sym(t,z,h)]=x1; B[ici&~a,sym(t,z,h)]=x2
        B[ici,sym(5,z,1)]=.003
        if z: B[(Z==-z)&(P==-z),sym(6,z,1)]=.01   # degagement refuse : rondelle au bout oppose, tirée par l'equipe qui defend z
        B[:,sym(7,z,1)]=.003
    return np.stack([Q0]*3),B
FO=slice(24,30)
def vrais(d,B):
    sil=np.log(np.clip(1-np.delete(B,np.arange(24,30),1).sum(1),1e-3,1)); lb=np.log(np.clip(B,1e-9,None)); X=np.zeros((TM,len(d['gs']),6),np.float32)+sil.astype(np.float32)
    np.add.at(X,(d['s'],d['g']),lb[:,d['S']].T.astype(np.float32)); X-=X.max(2,keepdims=True); return np.exp(X)
def fb(d,Q,B,trans=False):
    X=vrais(d,B); G=X.shape[1]; al=np.empty_like(X); Q=Q.astype(np.float32); fo=d['fo']; st=d['st']; pi0=np.full(6,1/6,np.float32); cur=np.tile(pi0,(G,1))
    for t in range(TM):
        if t: cur=np.einsum('gi,gij->gj',cur,Q[st[t]]); cur[fo[t]]=pi0
        cur=cur*X[t]; cur/=cur.sum(1,keepdims=True); al[t]=cur
    be=np.ones((G,6),np.float32); post=np.empty_like(X); post[-1]=al[-1]; C=np.zeros((3,6,6)); viv=d['viv']; ex=np.zeros((TM,G,2),np.float32) if trans else None; dm=Z==-1; dp=Z==1
    for t in range(TM-2,-1,-1):
        w=X[t+1]*be; Qt=Q[st[t+1]]; xi=al[t][:,:,None]*Qt*w[:,None,:]; xi/=xi.sum((1,2),keepdims=True); f=fo[t+1]; be=np.einsum('gij,gj->gi',Qt,w)
        ok=viv[t+1]&~f
        for k in range(3): C[k]+=xi[ok&(st[t+1]==k)].sum(0)
        if trans: ex[t,:,0]=xi[:,dm][:,:,~dm].sum((1,2))*ok; ex[t,:,1]=xi[:,dp][:,:,~dp].sum((1,2))*ok
        be[f]=1; be/=be.sum(1,keepdims=True); q=al[t]*be; post[t]=q/q.sum(1,keepdims=True)
    return post,C,ex
def maj(d,post,C,B):
    C=C+np.stack([C[0],C[2],C[1]])[:,MIR][:,:,MIR]; Q=C/C.sum(2,keepdims=True)
    n=(post*d['viv'][:,:,None]).sum((0,1)); N=np.zeros((NS,6)); np.add.at(N,d['S'],post[d['s'],d['g']]); N=N.T
    N=N+N[MIR][:,SMIR]; n=n+n[MIR]; B2=N/n[:,None]; F=N[:,FO]; B2[:,FO]=F/F.sum(0).clip(1); B2[B==0]=0; return Q,B2
def ajuste(d,n=8,Q=None,B=None,bav=True):
    if Q is None: Q,B=init()
    for i in range(n):
        post,C,_=fb(d,Q,B); Q,B=maj(d,post,C,B)
        if bav: q=post[d['c5']].mean(0); print(i,'5c5 zones',np.round([q[:2].sum(),q[2:4].sum(),q[4:].sum()],3),'poss locale en +',round(float(q[0]/q[:2].sum()),3),flush=True)
    return Q,B
def joueurs(d,arr,masque):
    """arr (TM,G,K) ; somme par ligne de presence."""
    c=np.zeros((TM+1,)+arr.shape[1:]); np.cumsum(arr*masque[:,:,None],0,dtype=np.float64,out=c[1:]); return c[d['b'],d['pi']]-c[d['a'],d['pi']]
