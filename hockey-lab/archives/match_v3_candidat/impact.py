"""Impact isole des joueurs (regression ridge sur les sequences), recalcule aux 10 jours, uniquement avec les matchs ANTERIEURS au bloc.
Sortie : impact_{ev|pp}.parquet = bloc, pid, off/def (xG et buts par 60 min, ecart a la moyenne), secondes ponderees. Usage : impact.py ev|pp"""
import sys,time,numpy as np,pandas as pd,scipy.sparse as sp; from scipy.linalg import cho_factor,cho_solve
from paths import OUT
MODE=sys.argv[1]; HL=400.; LAM=[60e3,200e3] if MODE=='ev' else [20e3,60e3]; Y=range(2012,2027)
S=pd.concat([pd.read_parquet(OUT/f'seq_{y}.parquet') for y in Y],ignore_index=True); D=pd.concat([pd.read_parquet(OUT/f'matchs_{y}.parquet',columns=['game','date']) for y in Y]).set_index('game').date
S=S[(S.gh==1)&(S.ga==1)]; S=S[(S.nh==5)&(S.na==5)] if MODE=='ev' else S[(S.nh-S.na).abs().eq(1)&(S.nh+S.na==9)]
o=pd.to_datetime(D); d0=o.min(); S['j']=((S.game.map(o)-d0).dt.days//10).astype(int)
hc,ac=[f'h{i}' for i in range(6)],[f'a{i}' for i in range(6)]; hp,ap=S[hc].to_numpy(),S[ac].to_numpy(); ids=np.unique(np.r_[hp.ravel(),ap.ravel()]); ids=ids[ids>0]; P=len(ids); print(MODE,len(S),'sequences',P,'joueurs',flush=True)
NC=8 # constante, domicile, pointage (3), reserve
def rows(att,dfn,home,dif,xg,go,dur):
    n=len(dur); I=[];J=[]
    for A,off in((att,0),(dfn,P)):
        r,c=np.nonzero(A); I.append(r); J.append(np.searchsorted(ids,A[r,c])+off)
    ds=np.clip(dif,-2,2); cov=np.c_[np.ones(n),home,ds==-2,ds==-1,ds==1,ds==2]
    r,c=np.nonzero(cov); I.append(r); J.append(2*P+c); I=np.concatenate(I); J=np.concatenate(J)
    return sp.csr_matrix((np.ones(len(I)),(I,J)),shape=(n,2*P+NC)),np.c_[xg,go]*3600/dur[:,None],dur
def block(z,h,a):
    n=len(z); one=np.ones(n)
    if MODE=='ev': q=[rows(h,a,one,z.dif.values,z.xh.values,z.bh.values,z.dur.values),rows(a,h,0*one,-z.dif.values,z.xa.values,z.ba.values,z.dur.values)]
    else:
        m=(z.nh>z.na).values; q=[]
        if m.any(): q.append(rows(h[m],a[m],one[m],z.dif.values[m],z.xh.values[m],z.bh.values[m],z.dur.values[m]))
        if (~m).any(): k=~m; q.append(rows(a[k],h[k],0*one[k],-z.dif.values[k],z.xa.values[k],z.ba.values[k],z.dur.values[k]))
    X=sp.vstack([r[0] for r in q]).tocsr(); y=np.vstack([r[1] for r in q]); w=np.concatenate([r[2] for r in q]); W=X.multiply(w[:,None]).tocsr(); return (X.T@W).tocoo(),X.T@(y*w[:,None])
G=np.zeros((2*P+NC,)*2,dtype=np.float32); b=np.zeros((2*P+NC,2)); out=[]; t0=time.time(); last=None; js=S.j.values
for j in sorted(S.j.unique()):
    if last is not None:
        r=.5**((j-last)*10/HL); G*=r; b*=r; dg=np.diag(G); act=np.flatnonzero(dg>1200); act=act[act<2*P]; k=np.r_[act,np.arange(2*P,2*P+6)]; Q=G[np.ix_(k,k)].astype(np.float64)
        rec={}
        for li,l in enumerate(LAM):
            R=Q.copy(); R[np.arange(len(act)),np.arange(len(act))]+=l; R[np.arange(len(act),len(k)),np.arange(len(act),len(k))]+=10; s=cho_solve(cho_factor(R,overwrite_a=True,check_finite=False),b[k],check_finite=False); rec[li]=s[:len(act)]
        off=act<P; a=pd.DataFrame(dict(pid=ids[act[off]],sec=dg[act[off]],o0=rec[0][off,0],o1=rec[1][off,0],og=rec[1][off,1])); e=pd.DataFrame(dict(pid=ids[act[~off]-P],d0=rec[0][~off,0],d1=rec[1][~off,0],dg=rec[1][~off,1])); out.append(a.merge(e,on='pid',how='outer').assign(bloc=j))
    m=js==j; g,v=block(S[m],hp[m],ap[m]); G[g.row,g.col]+=g.data.astype(np.float32); b+=v; last=j
R=pd.concat(out,ignore_index=True); R.to_parquet(OUT/f'impact_{MODE}.parquet'); print(len(R),R.bloc.nunique(),'blocs',f'{time.time()-t0:.0f}s')
f=R[R.bloc==R.bloc.max()].copy(); nm=pd.read_csv(OUT.parent.parent/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid'); f['nom']=f.pid.map(nm.joueur); f['pos']=f.pid.map(nm.pos); f['net']=f.o0-f.d0 if MODE=='ev' else f.o0
print(f[f.sec>(30000 if MODE=='ev' else 6000)].nlargest(15,'net')[['nom','pos','sec','o0','d0','net']].round(2).to_string(index=False))
