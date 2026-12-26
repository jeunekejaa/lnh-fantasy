"""EFFET INVISIBLE : ce que les buts font de plus ou de moins que nos buts attendus, partage entre tireur, gardien, coequipiers et defenseurs sur la glace (un seul calcul).
Regle sur 2016-2019 seulement ; lecture 2020-2025 = conf. Cible : les tirs de la saison SUIVANTE. invisible.py dev|conf"""
import sys,pathlib; MODE=sys.argv[1]; R0=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R0/'talent_v1')); from paths import *
import numpy as np,pandas as pd,scipy.sparse as sp,json; from scipy.sparse.linalg import cg
F_=[f'F{i}' for i in range(6)]; A_=[f'A{i}' for i in range(6)]
X=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','shooter','goalie','goal','xg_cal','en','sk_for','sk_ag']+F_+A_); X=X[(X.en==0)&(X.goalie>0)&(X.season>=2010)].reset_index(drop=True); X['p']=X.xg_cal.clip(.002,.97)
ids=np.unique(np.r_[X.shooter,X.goalie,X[F_+A_].values.ravel()]); ids=ids[ids>0]; N=len(ids); ix=lambda v:np.searchsorted(ids,v)
def mat(d):
    n=len(d); I=[np.arange(n),np.arange(n)]; K=[ix(d.shooter.values),ix(d.goalie.values)+N]; ok=d.shooter.values>0; K[0]=np.where(ok,K[0],0); W=[ok*1.,np.ones(n)]
    for j,(cs,o) in enumerate(((F_,2),(A_,3))):
        m=d[cs].values; g=m>0
        if j==0: g=g&(m!=d.shooter.values[:,None])
        r,c=np.nonzero(g); I.append(r); K.append(ix(m[r,c])+o*N); W.append(np.ones(len(r)))
    return sp.csr_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(K))),shape=(n,4*N))
M=mat(X); P=X.p.values; Y=X.goal.values.astype(float); SE=X.season.values; lo=np.log(P/(1-P))
def fit(t,lam,dec,hist=6):                                                     # effets connus avant la saison t ; lam=(tireur,gardien,coequipiers,defenseurs), inf = role absent
    k=(SE<t)&(SE>=t-hist); A=M[k]; w=dec**(t-1-SE[k]); c=pd.Series(Y[k]-P[k]).groupby(SE[k]).transform('mean').values; e=(Y[k]-P[k]-c)*w; v=P[k]*(1-P[k])*w; L=np.repeat(np.array(lam,float),N); on=np.isfinite(L); A=A[:,on]; G=A.T@A.multiply(v[:,None]).tocsr()+sp.diags(L[on]); b=np.zeros(4*N); b[on]=cg(G.tocsr(),A.T@e,rtol=1e-6,maxiter=400,M=sp.diags(1/G.diagonal()))[0]; return b
def ll(t,b):                                                                   # erreur par tir en t ; niveau de la ligue recale pour tous de la meme facon
    k=SE==t; z=lo[k]+(M[k]@b if b is not None else 0); a=0
    for _ in range(6): q=1/(1+np.exp(-z-a)); a+=(Y[k]-q).sum()/(q*(1-q)).sum()
    q=1/(1+np.exp(-z-a)); return -(Y[k]*np.log(q)+(1-Y[k])*np.log(1-q))
I_=np.inf
if __name__=='__main__':
    if MODE=='dev':
        YR=range(2016,2020); base=np.mean([ll(t,None).mean() for t in YR]); print(f'sans effet {base:.5f}'); te=lambda l,d:np.mean([ll(t,fit(t,l,d)).mean() for t in YR])-base; best=(0,None)
        for d in(.6,.8,1.):
            for a in(30,60,120): v=te((a,I_,I_,I_),d); best=min(best,(v,(a,d)),key=lambda z:z[0]); print(f'tireur {a} memoire {d}: {1e5*v:+.1f}')
        a,d=best[1]; cur=[a,I_,I_,I_]; bv=best[0]
        for r,nm in((1,'gardien'),(2,'coequipiers'),(3,'defenseurs')):
            for l in(100,200,400,800,1600,3200):
                c=cur.copy(); c[r]=l; v=te(c,d); print(f'+{nm} {l}: {1e5*v:+.1f}')
                if v<bv: bv=v; bc=c
            if bv<best[0]: cur=bc; best=(bv,None)
        print('CHOIX',cur,d,f'{1e5*bv:+.1f}'); (pathlib.Path(__file__).parent/'reglages.json').write_text(json.dumps(dict(lam=[None if not np.isfinite(v) else v for v in cur],dec=d)))
    else:
        g=json.loads((pathlib.Path(__file__).parent/'reglages.json').read_text()); lam=[I_ if v is None else v for v in g['lam']]; d=g['dec']; YR=range(2020,2026); rng=np.random.default_rng(3); et=[('sans',None),('tireur',[lam[0],I_,I_,I_]),('+gardien',[*lam[:2],I_,I_]),('+coequipiers',[*lam[:3],I_]),('+defenseurs',lam)]; E={n:[] for n,_ in et}; GA=[]
        for t in YR:
            GA.append(X.game.values[SE==t])
            for n,l in et: E[n].append(ll(t,fit(t,l,d) if l is not None else None))
        G=np.concatenate(GA); _,inv=np.unique(G,return_inverse=True); nt_=np.bincount(inv)
        for (a,_),(b,_) in zip(et,et[1:]):
            df=np.concatenate(E[b])-np.concatenate(E[a]); s=np.bincount(inv,df); bo=[(lambda i:s[i].sum()/nt_[i].sum())(rng.integers(0,len(s),len(s))) for _ in range(500)]; st=sum(y.mean()<x.mean() for x,y in zip(E[a],E[b])); print(f'{b:13s} contre {a:13s} {1e5*df.mean():+.2f} [{1e5*np.percentile(bo,2.5):+.2f};{1e5*np.percentile(bo,97.5):+.2f}] x10^-5, saisons {st}/6')