"""Impact isole v2 : joueur + equipe-saison (attaque et defense) + profil individuel comme point de depart. Calcule en fin de saison y avec les saisons <= y."""
import sys,time,itertools; from base import *; import scipy.sparse as sp; from scipy.linalg import cho_factor,cho_solve
Y=list(range(2012,2027)); t0=time.time(); D['y_so'],D['y_sd']=D.n_so,D.n_sd
IND=BOX+['xev_60','ch_60','fen_60','xpp_60','mult','pc_60','pd_60']           # aucune statistique « sur la glace »
YP=range(2015,2027); D['po'],D['pd_']=pr(IND,'y_so',YP),pr(IND,'y_sd',YP); PRI={y:z.set_index('pid')[['po','pd_']].fillna(0) for y,z in D.groupby('season')}
S=pd.concat([pd.read_parquet(MV/f'seq_{y}.parquet') for y in Y]); S=S[(S.gh==1)&(S.ga==1)&(S.nh==5)&(S.na==5)]; S['season']=S.game//1000000; M=pd.concat([pd.read_parquet(MV/f'matchs_{y}.parquet',columns=['game','H','A']) for y in Y]).set_index('game'); S['H'],S['A']=S.game.map(M.H),S.game.map(M.A)
ids=np.unique(S[[f'{p}{i}' for p in 'ha' for i in range(5)]].to_numpy()); P=len(ids); ts=sorted(set(zip(S.season,S.H))|set(zip(S.season,S.A))); ti={k:i for i,k in enumerate(ts)}; Q=len(ts); N=2*P+2*Q+6; GS={}
for y,z in S.groupby('season'):
    n=len(z); h,a=[np.searchsorted(ids,z[[f'{p}{i}' for i in range(5)]].to_numpy().ravel()) for p in 'ha']; r=np.repeat(np.arange(n),5); o=np.ones(5*n); H,A=[np.array([ti[(y,t)] for t in z[c]]) for c in 'HA']; ds=z.dif.clip(-2,2).values
    def X(u,v,hu,hv,home,d): c=sp.csr_matrix(np.c_[np.ones(n),np.full(n,float(home)),d==-2,d==-1,d==1,d==2].astype(float)); e=np.ones(n); k=np.arange(n); return sp.hstack([sp.csr_matrix((o,(r,u)),(n,P)),sp.csr_matrix((o,(r,v)),(n,P)),sp.csr_matrix((e,(k,hu)),(n,Q)),sp.csr_matrix((e,(k,hv)),(n,Q)),c])
    B=sp.vstack([X(h,a,H,A,1,ds),X(a,h,A,H,0,-ds)]).tocsr(); w=np.r_[z.dur,z.dur].astype(float); W=B.multiply(w[:,None]).tocsr(); yv=np.c_[np.r_[z.xh,z.xa],np.r_[z.bh,z.ba]]*3600/w[:,None]; GS[y]=((B.T@W).tocsr(),B.T@(yv*w[:,None]))
print('matrices',f'{time.time()-t0:.0f}s',flush=True); V=list(itertools.product((.55,.75),(0,1),(None,50e3,250e3),(60e3,120e3))); part=int(sys.argv[1]); out=[]
for y in range(2014,2027):
    for rho in (.55,.75):
        G=sum(GS[k][0]*rho**(y-k) for k in Y if k<=y); b=sum(GS[k][1]*rho**(y-k) for k in Y if k<=y); dg=G.diagonal(); act=np.flatnonzero(dg>6000); act=act[act<2*P+2*Q]; pl=act[act<2*P]; tq=act[act>=2*P]
        for i,(rh,pri,lt,lp) in enumerate(V):
            if rh!=rho or i%2!=part: continue
            k=np.r_[pl,tq,np.arange(N-6,N)] if lt else np.r_[pl,np.arange(N-6,N)]; R=G[k][:,k].toarray(); np_=len(pl); nt=len(tq) if lt else 0; q=np.r_[np.full(np_,lp),np.full(nt,lt or 0),np.full(6,10.)]; R[np.arange(len(k)),np.arange(len(k))]+=q; p0=np.zeros(len(k))
            if pri: pp=PRI[y]; p0[:np_]=[pp.po.get(ids[j],0) if j<P else pp.pd_.get(ids[j-P],0) for j in pl]
            s=cho_solve(cho_factor(R,overwrite_a=True,check_finite=False),b[k]+(q*p0)[:,None],check_finite=False); o=pl<P; e=pd.DataFrame(dict(pid=ids[pl[o]],O=s[:np_][o,0],Og=s[:np_][o,1])).merge(pd.DataFrame(dict(pid=ids[pl[~o]-P],Df=s[:np_][~o,0],Dg=s[:np_][~o,1])),on='pid',how='outer'); out.append(e.assign(season=y,v=f'rho{rho}_pri{pri}_eq{int((lt or 0)/1000)}_lp{int(lp/1000)}'))
pd.concat(out).to_parquet(OUT/f'imp2_{part}.parquet'); print('fini',f'{time.time()-t0:.0f}s')
