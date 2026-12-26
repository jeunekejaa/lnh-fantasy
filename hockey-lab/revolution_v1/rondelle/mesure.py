"""mesures() -> dict nom -> Series (pid, season) 2010-2026. Aucune note, aucun jugement. Valeur de la saison y = saisons y, y-1, y-2 (poids 1, .5, .25).
Parametres de reconstruction figes (theta.npy, regles sur EDGE 2021-22). Caches : lab/revolution_v1/rondelle/{jb,st}_{y}.
territoire : (zone off. - zone def.) par seconde a 5c5, avec le joueur moins sans lui (memes matchs)
part_off   : part zone off./(off.+def.), relative ; possession : part de possession, relative
sortie     : sorties de zone defensive par seconde passee dedans (grand = sejours courts), relative
retient    : MOINS les sorties de zone offensive par seconde passee dedans (grand = sejours longs), relative
silence    : part des secondes sans tir dangereux contre (xG>=.06) a 10 s pres, relative
bouclier   : MOINS le xG contre par seconde en zone defensive, relatif ; rendement : xG pour par seconde en zone offensive, relatif
iso_terr / iso_sortie / iso_retient : memes idees isolees par ridge (10 joueurs sur la glace + mises au jeu)"""
import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from regle import *
import scipy.sparse as sp
COL=['O','N','D','po','exD','exO','dg_a','dg_f','xf','xa','sec']; SWP=[2,1,0,10,5,4,7,6,9,8,10]
def saison(y):
    fj=O/f'jb_{y}.parquet'; fs=O/f'st_{y}.npz'
    if fj.exists() and fs.exists(): return
    z=np.load(O/'par0.npz'); d=charge(y); post,_,ex=fb(d,*deforme(z['Q'],z['B'],np.load(O/'theta.npy')),trans=True); G=len(d['gs']); X=np.zeros((TM,G,11),np.float32)
    X[:,:,0]=post[:,:,:2].sum(2); X[:,:,1]=post[:,:,2:4].sum(2); X[:,:,2]=post[:,:,4:].sum(2); X[:,:,3]=post[:,:,::2].sum(2); X[:,:,4]=ex[:,:,0]; X[:,:,5]=ex[:,:,1]; X[:,:,10]=1; del post,ex
    if y>=2012:
        x=pd.read_parquet(R/'lab/xg_v2/xg_final.parquet',columns=['game','season','t','home','xg_cal']); x=x[(x.season==y)&x.game.isin(d['gs'])&(x.t<TM)&(x.t>0)]; gi=np.searchsorted(d['gs'],x.game.values); s=x.t.values-1; h=x.home.values==1; v=x.xg_cal.values
        np.add.at(X,(s[h],gi[h],8),v[h]); np.add.at(X,(s[~h],gi[~h],9),v[~h])
        for m,c in((~h&(v>=.06),6),(h&(v>=.06),7)):   # dg_a : danger contre la locale
            f=np.zeros((TM+1,G)); np.add.at(f,(np.clip(s[m]-10,0,TM),gi[m]),1); np.add.at(f,(np.clip(s[m]+11,0,TM),gi[m]),-1); X[:,:,c]=f.cumsum(0)[:TM]>0
    ho=d['ho']; c5=d['c5']; v=joueurs(d,X,c5); po=v[:,3].copy(); v=np.where(ho[:,None],v,v[:,SWP]); v[:,3]=np.where(ho,po,v[:,10]-po)
    tm=np.where(ho,d['H'][d['pi']],d['A'][d['pi']]); j=pd.DataFrame(v,columns=COL).assign(pid=d['pid'],g=d['pi'],team=tm)[~d['G']].groupby(['pid','team','g']).sum()
    tot=(X*c5[:,:,None]).sum(0,dtype=np.float64); th=tot; ta=tot[:,SWP].copy(); ta[:,3]=tot[:,10]-tot[:,3]
    i=j.reset_index(); hh=i.team.values==d['H'][i.g.values]; T=np.where(hh[:,None],th[i.g.values],ta[i.g.values]); off=pd.DataFrame(T-j[COL].values,columns=['h_'+c for c in COL],index=j.index)
    pd.concat([j,off],axis=1).groupby(['pid','team']).sum().reset_index().assign(season=y).to_parquet(fj)
    # sequences a joueurs constants, 5c5
    K=TM+1; cut=np.zeros((K,G),bool); k=~d['G']; cut[d['a'],d['pi']]=True; cut[d['b'],d['pi']]=True; cut[0]=True; cut[:-1]|=d['fo']; cut[1:TM]|=c5[1:]!=c5[:-1]
    lab=cut.T.ravel().cumsum()-1; lab=lab.reshape(G,K).T; n=lab.max()+1; w5=c5; ll=lab[:TM][w5]; Y=np.stack([np.bincount(ll,X[:,:,c][w5],minlength=n) for c in(0,1,2,4,5,10)],1)
    q=d['S']//6==4; ss,gg,zz=d['s'][q],d['g'][q],(d['S'][q]%6)//2-1; mz=np.zeros(n); mz[lab[ss,gg]]=zz
    a=lab[d['a'],d['pi']][k]; b=lab[d['b'],d['pi']][k]; le=b-a; r=np.repeat(a,le)+np.arange(le.sum())-np.repeat(np.cumsum(le)-le,le); pi=np.repeat(d['pid'][k],le); hh=np.repeat(ho[k],le); keep=Y[:,5]>0; new=np.cumsum(keep)-1; m=keep[r]
    np.savez_compressed(fs,r=new[r[m]].astype(np.int32),pid=pi[m].astype(np.int32),h=hh[m],Y=Y[keep].astype(np.float32),mz=mz[keep].astype(np.int8))
def isole(y,lam=(6000.,6000.),base=2010):
    """ridge sur y, y-1, y-2. lam en secondes de glace (territoire) et secondes de zone (sorties)."""
    D_=[(np.load(O/f'st_{y-i}.npz'),.5**i) for i in(0,1,2) if y-i>=base]; ids=np.unique(np.concatenate([z['pid'] for z,_ in D_])); n=len(ids); A1=np.zeros((n+1,n+1)); b1=np.zeros(n+1); A2=np.zeros((2*n+3,2*n+3)); b2=np.zeros(2*n+3)
    for z,p in D_:
        Y=z['Y'].astype(float); r=z['r']; c=np.searchsorted(ids,z['pid']); h=z['h']; mz=z['mz'].astype(float); N=len(Y); sec=Y[:,5]
        U=sp.hstack([sp.csr_matrix((np.where(h,1.,-1.),(r,c)),(N,n)),sp.csr_matrix(mz[:,None])]).tocsr(); y1=Y[:,0]-Y[:,2]   # nul en moyenne par symetrie
        A1+=p*(U.T@U.multiply(sec[:,None]).tocsr()).toarray(); b1+=p*(U.T@y1)
        # sorties : defenseurs de la zone (col 0..n) contre attaquants (n..2n) ; bout - : la locale defend
        for zone,sor,dl,zz in((2,3,True,-mz),(1-1,4,False,mz)):
            w=Y[:,zone]; e=Y[:,sor]; cc=np.where(h==dl,c,c+n); V=sp.hstack([sp.csr_matrix((np.ones(len(r)),(r,cc)),(N,2*n)),sp.csr_matrix(np.c_[zz>0,zz!=0,np.ones(N)].astype(float))]).tocsr()
            A2+=p*(V.T@V.multiply(w[:,None]).tocsr()).toarray(); b2+=p*(V.T@e)
    l1=np.r_[np.full(n,lam[0]),1e-3]; l2=np.r_[np.full(2*n,lam[1]),np.full(3,1e-3)]; t=np.linalg.solve(A1+np.diag(l1),b1)[:n]; s=np.linalg.solve(A2+np.diag(l2),b2); ix=pd.MultiIndex.from_arrays([ids,np.full(n,y)],names=['pid','season']); return pd.DataFrame(dict(iso_terr=t,iso_sortie=s[:n],iso_retient=-s[n:2*n]),index=ix)
def pos():
    q=pd.concat([pd.read_parquet(f,columns=['pid','pos']) for f in sorted((R/'lab/xg_v2').glob('jm_20*.parquet'))]); return (q.pos=='D').groupby(q.pid).mean()>.5
DEF=dict(territoire=(lambda q,p:q[p+'O']-q[p+'D'],'sec',12000),part_off=(lambda q,p:q[p+'O'],'OD',9000),possession=(lambda q,p:q[p+'po'],'sec',12000),sortie=(lambda q,p:q[p+'exD'],'D',6000),retient=(lambda q,p:-q[p+'exO'],'O',6000),silence=(lambda q,p:-q[p+'dg_a'],'sec',12000),bouclier=(lambda q,p:-q[p+'xa'],'D',9000),rendement=(lambda q,p:q[p+'xf'],'O',9000))
def mesures(ys=range(2010,2027),iso=True):
    for y in ys: saison(y)
    q=pd.concat([pd.read_parquet(O/f'jb_{y}.parquet') for y in ys]); q['OD']=q.O+q.D; q['h_OD']=q.h_O+q.h_D; isd=pos(); o={}
    for k,(f,de,pr) in DEF.items():
        n=f(q,'')-q[de]*f(q,'h_')/q['h_'+de]; r=pd.DataFrame(dict(pid=q.pid,season=q.season,n=n,d=q[de])).groupby(['pid','season']).sum()
        if k in('silence','bouclier','rendement'): r=r[r.index.get_level_values(1)>=2012]
        c=sum((r.reset_index().assign(season=lambda z:z.season+i).set_index(['pid','season'])*.5**i).reindex(r.index).fillna(0) for i in(0,1,2)); v=c.n/c.d; g=[c.index.get_level_values(1),isd.reindex(c.index.get_level_values(0)).fillna(False).astype(bool).values]; mu=(c.n.groupby(g).transform('sum')/c.d.groupby(g).transform('sum')); o[k]=((c.n+pr*mu)/(c.d+pr)).rename(k)
    if iso:
        fi=O/'iso.parquet'; I=pd.read_parquet(fi) if fi.exists() else None
        if I is None or not set(ys)<=set(I.index.get_level_values(1)): I=pd.concat([isole(y,base=min(ys)) for y in ys]); I.to_parquet(fi)
        o.update({k:I[k] for k in I})
    return o
if __name__=='__main__':
    for y in range(int(sys.argv[1]),int(sys.argv[2])+1): saison(y); print(y,round(time.time()-t0),flush=True)
