"""Segments a joueurs constants en 5 contre 4 (un gardien de chaque cote). python seg.py y0 y1 -> lab/revolution_v1/special/sg_{y}.npz
Y : sec, sO (secondes en zone offensive de l'avantage), sN, sD, sorties de sO, entrees en sO, tentatives AN, xG AN, tentatives DN, xG DN. PP (n,5), PK (n,4) : joueurs. z : zone de la mise au jeu qui ouvre le segment (+1 = offensive pour l'avantage).
own (n,5,2) : tentatives et xG de chacun des 5 joueurs de l'avantage. deb : secondes depuis le debut de l'avantage. dom : l'avantage est a la locale."""
import sys,pathlib,time; H0=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(H0.parent/'rondelle'))
from regle import *
LS=R/'lab/revolution_v1/special'
def seg(y):
    f=LS/f'sg_{y}.npz'
    if f.exists(): return np.load(f)
    d=charge(y); z0=np.load(O/'par0.npz'); post,_,ex=fb(d,*deforme(z0['Q'],z0['B'],np.load(O/'theta.npy')),trans=True); G=len(d['gs'])
    zp=post[:,:,:2].sum(2); zm=post[:,:,4:].sum(2); del post
    def ent(zz,e): v=np.zeros_like(zz); v[1:]=zz[1:]-zz[:-1]+e[:-1]; v[d['fo']]=0; return np.clip(v,0,1)
    ep,em=ent(zp,ex[:,:,1]),ent(zm,ex[:,:,0]); xp,xm=ex[:,:,1],ex[:,:,0]
    n={}
    for nm,m in(('sh',d['ho']&~d['G']),('sa',~d['ho']&~d['G']),('gh',d['ho']&d['G']),('ga',~d['ho']&d['G'])):
        c=np.zeros((TM+1,G),np.int16); np.add.at(c,(d['a'][m],d['pi'][m]),1); np.add.at(c,(d['b'][m],d['pi'][m]),-1); n[nm]=c.cumsum(0)[:TM]
    g1=(n['gh']==1)&(n['ga']==1)&d['viv']; st=np.where(g1&(n['sh']==5)&(n['sa']==4),1,np.where(g1&(n['sh']==4)&(n['sa']==5),-1,0)).astype(np.int8)
    K=TM+1; cut=np.zeros((K,G),bool); k=~d['G']; cut[d['a'],d['pi']]=True; cut[d['b'],d['pi']]=True; cut[0]=True; cut[:-1]|=d['fo']; cut[1:TM]|=st[1:]!=st[:-1]
    lab=(cut.T.ravel().cumsum()-1).reshape(G,K).T; N=lab.max()+1; w=st!=0; l=lab[:TM][w]; s1=st[w]==1
    sm=lambda a,b:np.bincount(l,np.where(s1,a[w],b[w]),minlength=N)
    one=np.ones_like(zp); sec=np.bincount(l,minlength=N); sO=sm(zp,zm); sD=sm(zm,zp); Y=[sec,sO,sec-sO-sD,sD,sm(xp,xm),sm(ep,em)]
    e=pd.read_parquet(L/f'ev_{y}.parquet',columns=['game','t','typ','H','own','x','p1']); e=e[(e.t<TM)&(e.t>0)&e.typ.isin(['shot-on-goal','missed-shot','goal','blocked-shot'])&e.game.isin(d['gs'])]
    pr=pd.DataFrame(dict(g=d['pi'],pid=d['pid'],ho=d['ho'])).drop_duplicates(['g','pid']).set_index(['g','pid']).ho
    gi=np.searchsorted(d['gs'],e.game.values); s=e.t.values-1; h=pr.reindex(pd.MultiIndex.from_arrays([gi,e.p1.values])).values; ok=pd.notna(h); gi,s,h,p1=gi[ok],s[ok],h[ok].astype(bool),e.p1.values[ok]; q=st[s,gi]; pp=(q!=0)&((q==1)==h); pk=(q!=0)&((q==1)!=h); ls=lab[s,gi]
    x=pd.read_parquet(R/'lab/xg_v2/xg_final.parquet',columns=['game','season','t','home','xg_cal','shooter']); x=x[(x.season==y)&x.game.isin(d['gs'])&(x.t<TM)&(x.t>0)]; gx=np.searchsorted(d['gs'],x.game.values); sx=x.t.values-1; hx=x.home.values==1; qx=st[sx,gx]; ppx=(qx!=0)&((qx==1)==hx); pkx=(qx!=0)&((qx==1)!=hx); lx=lab[sx,gx]; v=x.xg_cal.values
    Y+=[np.bincount(ls[pp],minlength=N),np.bincount(lx[ppx],v[ppx],minlength=N),np.bincount(ls[pk],minlength=N),np.bincount(lx[pkx],v[pkx],minlength=N)]; Y=np.stack(Y,1)
    # joueurs par segment
    a=lab[d['a'],d['pi']][k]; b=lab[d['b'],d['pi']][k]; le=b-a; r=np.repeat(a,le)+np.arange(le.sum())-np.repeat(np.cumsum(le)-le,le); pi=np.repeat(d['pid'][k],le); hh=np.repeat(d['ho'][k],le); side=np.zeros(N,np.int8); side[l]=st[w]; keep=sec>0; m=keep[r]; r,pi,hh=r[m],pi[m],hh[m]; ipp=(side[r]==1)==hh
    def grille(mm,c):
        o=np.lexsort((pi[mm],r[mm])); rr,pp_=r[mm][o],pi[mm][o]; n_=np.bincount(rr,minlength=N); bad=(n_!=c)&keep; good=~bad[rr]; M=np.zeros((N,c),np.int64); M[np.unique(rr[good])]=pp_[good].reshape(-1,c); return M,bad
    PP,b1=grille(ipp,5); PK,b2=grille(~ipp,4); keep&=~b1&~b2
    own=np.zeros((N,5,2))
    for lab_,who,val,j in((ls[pp],p1[pp],np.ones(pp.sum()),0),(lx[ppx],x.shooter.values[ppx],v[ppx],1)):
        eq=PP[lab_]==who[:,None]; i=eq.argmax(1); u=eq.any(1); np.add.at(own,(lab_[u],i[u],j),val[u])
    fz=np.zeros(N); q=d['S']//6==4; fz[lab[d['s'][q],d['g'][q]]]=(d['S'][q]%6)//2-1; fz*=side
    fo=np.zeros(N,bool); fo[lab[:TM][d['fo']]]=True
    # secondes ecoulees depuis le debut de l'avantage
    c=np.zeros((TM,G),np.int32); run=np.zeros(G,np.int32)
    for t in range(TM): run=np.where((st[t]!=0)&((t==0)|(st[t]==st[t-1])),run+1,(st[t]!=0).astype(np.int32)); c[t]=run
    deb=np.full(N,9999); np.minimum.at(deb,l,c[w]-1); gm=np.zeros(N,np.int64); gm[lab[:TM]]=d['gs'][None,:]
    np.savez_compressed(f,Y=Y[keep].astype(np.float32),PP=PP[keep],PK=PK[keep],own=own[keep].astype(np.float32),z=fz[keep].astype(np.int8),fo=fo[keep],deb=deb[keep].astype(np.int16),dom=side[keep]==1,game=gm[keep],H=d['H'][np.searchsorted(d['gs'],gm[keep])],A=d['A'][np.searchsorted(d['gs'],gm[keep])]); print('rejetes',round(float(sec[(b1|b2)].sum()/sec.sum()),4),end=' '); return np.load(f)
if __name__=='__main__':
    for y in range(int(sys.argv[1]),int(sys.argv[2])+1):
        t0=time.time(); z=seg(y); Y=z['Y'].sum(0); print(y,len(z['Y']),'h',round(Y[0]/3600),'zones',np.round(Y[1:4]/Y[0],3),'sorties/entrees par h',np.round(Y[4:6]/Y[0]*3600,1),'tirs xG par h',np.round(Y[6:]/Y[0]*3600,2),'own',np.round(z['own'].sum((0,1))/Y[6:8],3),round(time.time()-t0),'s',flush=True)
