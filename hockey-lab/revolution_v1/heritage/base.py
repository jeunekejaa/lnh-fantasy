"""Heritage : par saison, residus de xG apres le depart d'un joueur. python base.py 2012 2013 ...
Ecrit lab/revolution_v1/heritage/j_{y}.parquet (joueur x moitie), r_{y} (effets isoles) et m_{y}.parquet (faits de ligue par match).
Convention : la seconde i couvre ]i, i+1] ; un tir a t tombe dans la seconde t-1. Temps reglementaire, 5 contre 5 avec gardiens."""
import sys,pathlib,time,numpy as np,pandas as pd,scipy.sparse as sp
R=pathlib.Path(__file__).resolve().parents[2]; L=R/'lab/revolution_v1'; O=L/'heritage'; T=3601; WS=(10,20,30,45); LAM=30000.
def saison(y,xg):
    ev=pd.read_parquet(L/f'ev_{y}.parquet',columns=['game','t','typ','own','H','A','x']); pr=pd.read_parquet(L/f'pr_{y}.parquet')
    x=xg[(xg.season==y)&(xg.t<=3600)&(xg.t>0)]; games=np.intersect1d(np.intersect1d(ev.game.unique(),pr.game.unique()),x.game.unique()); nG=len(games); N=nG*T
    H=ev.groupby('game').H.first().reindex(games).values
    f=lambda d:d[d.game.isin(games)].copy()
    ev,pr,x=f(ev),f(pr),f(x); ev=ev[ev.t<=3600]; pr['b']=pr.b.clip(upper=3600); pr=pr[pr.b>pr.a]
    for d in (ev,pr,x): d['g']=np.searchsorted(games,d.game.values)
    pr['s']=(pr.team.values!=H[pr.g]).astype(int); pr=pr.sort_values(['g','pid','a']).reset_index(drop=True)
    A=pr.g.values*T+pr.a.values; B=pr.g.values*T+pr.b.values; S=pr.s.values; G=pr.G.values
    def cnt(m): return (np.cumsum(np.bincount(A[m],minlength=N+1)-np.bincount(B[m],minlength=N+1)))[:N]
    ok=np.ones(N,bool)
    for s in (0,1): ok&=(cnt((S==s)&~G)==5)&(cnt((S==s)&G)==1)
    X=np.zeros((2,N)); xs=(x.team.values!=H[x.g]).astype(int); np.add.at(X,(xs,x.g.values*T+x.t.values-1),x.xg_cal.values); X*=ok
    e=ev.g.values*T+ev.t.values; typ=ev.typ.values.astype(str); hx=ev.x.values
    go=typ=='goal'; d=np.bincount(e[go],np.where(ev.own.values[go]==H[ev.g.values[go]],1,-1),N).reshape(nG,T).cumsum(1); diff=np.clip(d,-2,2).astype(int).ravel()
    # --- effets isoles des joueurs sur la glace (ridge) par segments ou personne ne change
    sk=~G; br=np.unique(np.concatenate([A[sk],B[sk],e[go],np.arange(nG)*T,[N]])); st,en=br[:-1],br[1:]; ln=en-st; w=ok[st]*ln.astype(float)
    C0=np.c_[np.zeros(2),np.cumsum(X,1)]; Y=C0[:,en]-C0[:,st]
    ids,pi=np.unique(pr.pid.values[sk],return_inverse=True); nP=len(ids); i0=np.searchsorted(st,A[sk]); n=np.searchsorted(st,B[sk])-i0
    seg=np.repeat(i0-np.r_[0,np.cumsum(n)[:-1]],n)+np.arange(n.sum()); pp=np.repeat(pi,n); ss=np.repeat(S[sk],n); nS=len(st); ds=diff[st]; rows=[]; cols=[]
    for s in (0,1):
        m=ss==s; rows+=[seg[m]+s*nS,seg[m]+(1-s)*nS,np.arange(nS)+s*nS,np.arange(nS)+s*nS]; cols+=[pp[m],pp[m]+nP,np.full(nS,2*nP+s),2*nP+4+(ds if s==0 else -ds)]
    M=sp.csr_matrix((np.ones(sum(map(len,rows))),(np.concatenate(rows),np.concatenate(cols))),(2*nS,2*nP+7)); W=np.r_[w,w]; yy=Y.ravel(); keep=W>0; M=M[keep]
    XX=(M.T@(sp.diags(W[keep])@M)).toarray(); XX[np.arange(2*nP),np.arange(2*nP)]+=LAM; k=np.arange(2*nP,2*nP+7); XX[k,k]+=1
    be=np.linalg.solve(XX,M.T@yy[keep]); p=np.zeros(2*nS); p[keep]=M@be; p=p.reshape(2,nS)
    RS=X-np.stack([np.repeat(p[s],ln) for s in (0,1)])*ok   # residu par seconde, attaque du cote s
    C=np.c_[np.zeros(2),np.cumsum(RS,1)]; CX=C0; CE=np.r_[0,np.cumsum(ok)]
    # --- etat a chaque seconde : mise au jeu (zone) ou derniere position connue (12 s au plus)
    zz=np.where(hx>25,1,np.where(hx<-25,-1,0)); fo=np.full(N,9); q=(typ=='faceoff')&~np.isnan(hx); fo[e[q]]=zz[q]; isfo=np.zeros(N,bool); isfo[e[typ=='faceoff']]=True
    lt=np.full(N,-99999); lz=np.zeros(N,int); q=(~np.isnan(hx))&~np.isin(typ,['penalty','stoppage']); lt[e[q]]=e[q]; lz[e[q]]=zz[q]; lt=np.maximum.accumulate(lt); lz=lz[np.maximum(lt,0)]; age=np.arange(N)-lt
    pfin=lambda t:np.where(t%T>0,((t%T-1)//1200+1)*1200,1200)+t//T*T
    def etat(t,s):   # 0-2 mise au jeu D/N/O, 3 inconnue ; 4-6 au vol rondelle D/N/O, 7 au vol inconnue
        sg=1-2*s; return np.where(isfo[t],np.where(fo[t]==9,3,fo[t]*sg+1),np.where(age[t]<=12,lz[t]*sg+5,7))
    J=pr[sk].reset_index(drop=True); a,b,s=A[sk],B[sk],S[sk]; o1=1-s; same=np.r_[(J.pid.values[1:]==J.pid.values[:-1])&(J.g.values[1:]==J.g.values[:-1]),False]
    nx=np.where(same,np.r_[a[1:],0],10**12); prv=np.r_[0,np.where(same[:-1],b[:-1],0)]; pe=pfin(b); real=(b<pe)&(nx>b+2)   # vraie sortie, pas la fin de periode
    def win(u,v,c,k): return c[k,np.maximum(u,v)]-c[k,u]
    F={}; cv=etat(np.minimum(b,N-1),s); ca=etat(a,s); pos=J.pid.map(POS).fillna(0).astype(int).values
    for W_ in WS:
        v=np.maximum(b,np.minimum(np.minimum(b+W_,nx),pe)); F[f'e{W_}']=(CE[v]-CE[b])*real; F[f'f{W_}']=win(b,v,C,s)*real; F[f'g{W_}']=win(b,v,C,o1)*real
    e30,f30,g30=F['e30'],F['f30'],F['g30']; ex=np.maximum(np.bincount(cv,e30,8),1); val=np.c_[np.bincount(cv,f30,8)/ex,np.bincount(cv,g30,8)/ex]
    F['cf30']=f30-val[cv,0]*e30; F['cg30']=g30-val[cv,1]*e30; fly=cv>=4; F['fe30']=e30*fly; F['ff30']=f30*fly; F['fg30']=g30*fly
    vn=val[:,0]-val[:,1]; F['n']=real*1; F['laisse']=vn[cv]*30*real; na=a%T%1200!=0; F['na']=na*1; F['recu']=vn[ca]*30*na
    for lo,hi in ((0,20),(20,40),(40,60),(60,999)):
        u=np.minimum(a+lo,b); v=np.minimum(a+hi,b); F[f'ae{lo}']=CE[v]-CE[u]; F[f'af{lo}']=win(u,v,C,s); F[f'ag{lo}']=win(u,v,C,o1)
    # temoin : les 30 s AVANT son arrivee (il ne peut pas les avoir causees)
    deb=a//T*T+np.maximum(a%T-1,0)//1200*1200; u=np.minimum(np.maximum(np.maximum(a-30,prv),deb),a); F['be']=CE[a]-CE[u]; F['bf']=win(u,a,C,s); F['bg']=win(u,a,C,o1)
    F=pd.DataFrame(F); F['pid']=J.pid.values; F['team']=J.team.values; F['moitie']=J.game.values%2; F['pos']=pos
    out=F.groupby(['pid','team','pos','moitie']).sum().reset_index()
    for e_,cs in (('e30',('f30','g30','cf30','cg30')),('e10',('f10','g10')),('e20',('f20','g20')),('e45',('f45','g45')),('fe30',('ff30','fg30')),('be',('bf','bg'))):
        t=out.groupby(['team','pos','moitie'])
        for c in cs: out['t'+c]=out[c]-out[e_]*(t[c].transform('sum')/t[e_].transform('sum').clip(lower=1))   # moins le niveau moyen de l'equipe
    out['season']=y; out.to_parquet(O/f'j_{y}.parquet'); pd.DataFrame(dict(pid=ids,off=be[:nP],dfs=be[nP:2*nP],season=y)).to_parquet(O/f'r_{y}.parquet')
    # --- faits de ligue par match
    g=J.g.values; m={}
    def add(k,vals): m[k]=np.bincount(g,vals,nG)
    for i in range(0,90,5):
        u=np.minimum(a+i,b); v=np.minimum(a+i+5,b)
        for nm,arr in (('e',CE[v]-CE[u]),('f',win(u,v,C,s)),('g',win(u,v,C,o1)),('xf',win(u,v,CX,s)),('xg',win(u,v,CX,o1))): add(f'age{i}_{nm}',arr)
    lo_=(b-a)>=60; u=np.minimum(a+60,b); add('lg_n',lo_*1.); add('lg_e',(CE[b]-CE[u])*lo_); add('lg_f',win(u,b,C,s)*lo_); add('lg_g',win(u,b,C,o1)*lo_)
    add('lga_e',e30*lo_); add('lga_f',f30*lo_); add('lga_g',g30*lo_)
    for k in range(8):
        q=(cv==k)&real; add(f'c{k}_n',q*1.); add(f'c{k}_e',e30*q); add(f'c{k}_f',f30*q); add(f'c{k}_g',g30*q)
    # decision de changer : evenement localise a 5c5 ; 2 patineurs et plus sortent au vol dans les 5 s, contre personne ; suite de t+5 a t+35
    tm=ev.t.values%1200; q=(~np.isnan(hx))&np.isin(typ,['hit','giveaway','takeaway','missed-shot','blocked-shot','shot-on-goal'])&(tm<1160)&(tm>20); te=np.unique(e[q]); te=te[ok[te-1]&ok[te]]
    stp=np.r_[0,np.cumsum(np.bincount(e[np.isin(typ,['stoppage','faceoff','goal','period-end'])],minlength=N))]; te=te[stp[te+6]-stp[te]==0]; gt=te//T
    for sd in (0,1):
        q=(s==sd)&real; cb=np.r_[0,np.cumsum(np.bincount(b[q],minlength=N))]; k=cb[te+6]-cb[te+1]; z=lz[te]*(1-2*sd); vf=np.minimum(te+35,pfin(te)); E=CE[vf]-CE[te+5]; ff=C[sd,vf]-C[sd,te+5]; gg=C[1-sd,vf]-C[1-sd,te+5]
        for z_ in (-1,0,1):
            for ch,mm in ((0,k==0),(1,k>=2)):
                r=(z==z_)&mm
                for nm,arr in (('n',r*1.),('e',E*r),('f',ff*r),('g',gg*r)): kk=f'd{z_}_{ch}_{nm}'; m[kk]=m.get(kk,0)+np.bincount(gt,arr,nG)
    # fatigue a situation egale : meme zone de la rondelle au moment t, age moyen des 5 patineurs, suite de t a t+20
    for sd in (0,1):
        q=s==sd; ag=(np.cumsum(np.bincount(a[q],minlength=N+1)-np.bincount(b[q],minlength=N+1)),np.cumsum(np.bincount(a[q],a[q],N+1)-np.bincount(b[q],a[q],N+1))); my=te-ag[1][te]/np.maximum(ag[0][te],1); z=lz[te]*(1-2*sd); vf=np.minimum(te+20,pfin(te)); E=CE[vf]-CE[te]; ff=C[sd,vf]-C[sd,te]; gg=C[1-sd,vf]-C[1-sd,te]
        for z_ in (-1,0,1):
            for bi,(lo,hi) in enumerate(((0,15),(15,30),(30,45),(45,60),(60,999))):
                r=(z==z_)&(my>=lo)&(my<hi)&(ag[0][te]==5)
                for nm,arr in (('n',r*1.),('e',E*r),('f',ff*r),('g',gg*r)): kk=f'v{z_}_{bi}_{nm}'; m[kk]=m.get(kk,0)+np.bincount(gt,arr,nG)
    m=pd.DataFrame(m); m['game']=games; m['season']=y; m.to_parquet(O/f'm_{y}.parquet'); return ok.sum()/nG/60,vn*3600
xg=pd.read_parquet(R/'lab/xg_v2/xg_final.parquet',columns=['game','season','t','team','xg_cal'])
POS={}
for f_ in sorted((R/'lab/xg_v2').glob('jm_*.parquet')):
    q=pd.read_parquet(f_,columns=['pid','pos']).drop_duplicates('pid'); POS.update(dict(zip(q.pid,(q.pos=='D').astype(int))))
if __name__=='__main__':
    O.mkdir(exist_ok=True)
    if len(sys.argv)<2: print(xg.season.value_counts().sort_index().to_dict())
    for y in map(int,sys.argv[1:]):
        t0=time.time(); r=saison(y,xg); print(y,'min 5c5/match %.1f'%r[0],'etats net xG/60',np.round(r[1],2),'%.0fs'%(time.time()-t0),flush=True)
