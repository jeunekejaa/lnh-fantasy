"""mesures() -> dict nom -> Series (pid, season), 2010-2026 (xG : 2012+). Ne juge rien. La valeur de y n'utilise que y, y-1, y-2 (poids 1, .5, .25). Grand = bon pour le joueur.
Regression ridge en 5 contre 4 : 5 joueurs de l'avantage + 4 du desavantage + zone de la mise au jeu, temps ecoule, domicile, saison.
an_* (avantage) : tirs, xg, zone (part du temps en zone offensive), entree (entrees par seconde hors zone), garde (MOINS les sorties par seconde de zone), propre / mult (ses tirs a lui / ceux qu'il ajoute a chacun de ses 4 coequipiers), mult_xg
dn_* (desavantage) : tirs, xg (MOINS ce qu'on accorde), zone, refuse (MOINS les entrees), degage (sorties par seconde de zone), contre (tirs pour son equipe a 4)
*_mises : mises au jeu gagnees (prudence 100). *_brut : avec le joueur moins sans lui, memes matchs, prudence 1 h.
Les zones viennent de la reconstruction de revolution_v1/rondelle."""
from seg import *
import scipy.sparse as sp
LAM=dict(tirs=8000.,xg=18000.,zone=4000.,entree=3000.,sortie=6000.,contre=20000.,propre=2500.,mult=16000.)
def charge_(y,f=1.,base=2010): return [(y-i,seg(y-i),f*.5**i) for i in(0,1,2) if y-i>=base]
def ctl(z,i,k):
    d=z['deb']; q=z['z']; f=z['fo']; c=np.c_[f&(q==1),f&(q==0),f&(q==-1),d<10,(d>=10)&(d<30),d>=90,z['dom']].astype(float); s=np.zeros((len(d),k)); s[:,i]=1; return np.c_[c,s]
def iso(y,lam=1.,garde=None,base=2010):
    L_=charge_(y,base=base); ids=np.unique(np.concatenate([np.r_[z['PP'].ravel(),z['PK'].ravel()] for _,z,_ in L_])); n=len(ids); nc=7+len(L_); Q=dict(tirs=(0,6),xg=(9,7),zone=(0,1),entree=(-1,5),sortie=(1,4),contre=(0,8)); m2=2*n+nc; A={k:np.zeros((m2,m2)) for k in(0,-1,1,9)}; B={k:np.zeros(m2) for k in Q}
    m3=3*n+nc; A3=np.zeros((m3,m3)); A4=np.zeros((m3,m3)); B3=np.zeros((m3,2))
    for i,(yy,z,p) in enumerate(L_):
        s=np.ones(len(z['Y']),bool) if garde is None else garde(z); Y=z['Y'][s].astype(float); a=np.searchsorted(ids,z['PP'][s]); b=np.searchsorted(ids,z['PK'][s]); C=ctl(z,i,len(L_))[s]; N=len(Y); r5=np.repeat(np.arange(N),5); r4=np.repeat(np.arange(N),4)
        V=sp.csr_matrix(sp.hstack([sp.csr_matrix((np.ones(9*N),(np.r_[r5,r4],np.r_[a.ravel(),n+b.ravel()])),(N,2*n)),sp.csr_matrix(C)])); W={0:Y[:,0],1:Y[:,1],-1:np.clip(Y[:,0]-Y[:,1],0,None),9:Y[:,0]*(yy>=2012)}
        for k in A: A[k]+=p*(V.T@sp.diags(W[k])@V).toarray()
        for k,(_,c) in Q.items(): B[k]+=p*(V.T@Y[:,c])
        # une ligne par joueur de l'avantage : lui, ses 4 coequipiers, les 4 adversaires
        R5=np.arange(5*N); own=sp.csr_matrix((np.ones(5*N),(R5,a.ravel())),(5*N,n)); j=np.array([[q for q in range(5) if q!=h] for h in range(5)]); mt=sp.csr_matrix((np.ones(20*N),(np.repeat(R5,4),a[:,j].ravel())),(5*N,n)); op=sp.csr_matrix((np.ones(20*N),(np.repeat(R5,4),np.repeat(b,5,0).ravel())),(5*N,n))
        U=sp.csr_matrix(sp.hstack([own,mt,op,sp.csr_matrix(np.repeat(C,5,0))])); q3=p*(U.T@sp.diags(np.repeat(Y[:,0],5))@U).toarray(); A3+=q3; A4+=q3*(yy>=2012); B3+=p*(U.T@z['own'][s].reshape(-1,2).astype(float))
    S={k:np.linalg.solve(A[w]+np.diag(np.r_[np.full(2*n,lam*LAM[k]),np.full(nc,1e-2)]),B[k]) for k,(w,_) in Q.items()}; o={}
    for k,nom,sg in(('tirs','tirs',1),('xg','xg',1),('zone','zone',1),('entree','entree',1),('sortie','garde',-1)): o['an_'+nom]=sg*S[k][:n]
    for k,nom,sg in(('tirs','tirs',-1),('xg','xg',-1),('zone','zone',-1),('entree','refuse',-1),('sortie','degage',1),('contre','contre',1)): o['dn_'+nom]=sg*S[k][n:2*n]
    T=np.linalg.solve(A3+np.diag(np.r_[np.full(n,lam*LAM['propre']),np.full(2*n,lam*LAM['mult']),np.full(nc,1e-2)]),B3); T2=np.linalg.solve(A4+np.diag(np.r_[np.full(n,2*lam*LAM['propre']),np.full(2*n,2*lam*LAM['mult']),np.full(nc,1e-2)]),B3)
    o['an_propre']=T[:n,0]; o['an_mult']=T[n:2*n,0]; o['an_mult_xg']=T2[n:2*n,1]
    D0=np.diag(A[0]); o=pd.DataFrame(o,index=pd.MultiIndex.from_arrays([ids,np.full(n,y)],names=['pid','season'])); o['s_an']=D0[:n]; o['s_dn']=D0[n:2*n]; return o
def net_contexte(z):
    """tentatives et xG moins ce que donnent zone de mise au jeu, temps ecoule et domicile (regression ponderee, une saison)"""
    Y=z['Y'].astype(float).copy(); C=ctl(z,0,1); W=Y[:,0]; G_=C.T@(W[:,None]*C)+1e-3*np.eye(C.shape[1])
    for c in(6,7): b=np.linalg.solve(G_,C.T@Y[:,c]); Y[:,c]+=W*(Y[:,c].sum()/W.sum()-C@b)
    return Y
def equipe(I,ys):
    """colonne moins la moyenne (ponderee par le temps en desavantage / avantage) de ses equipes de la saison"""
    o=[]
    for y in ys:
        z=seg(y); J=I.xs(y,level=1); S_=z['Y'][:,0].astype(float); r=[]
        for nm,P,at in(('an',z['PP'],z['dom']),('dn',z['PK'],~z['dom'])):
            c=[k for k in J if k[:2]==nm]; te=np.where(at,z['H'],z['A']); k=P.shape[1]; q=pd.DataFrame(dict(team=np.repeat(te,k),pid=P.ravel(),s=np.repeat(S_,k))).groupby(['team','pid']).s.sum().reset_index(); v=J[c].reindex(q.pid).values; s=q.s.values[:,None]; m=pd.DataFrame(v*s).groupby(q.team.values).transform('sum').values/pd.DataFrame(s).groupby(q.team.values).transform('sum').values; r.append(pd.DataFrame((v-m)*s,columns=[a+'_rel' for a in c]).groupby(q.pid.values).sum().div(q.groupby('pid').s.sum(),axis=0))
        q=pd.concat(r,axis=1); q.index.name='pid'; o.append(q.assign(season=y).set_index('season',append=True))
    return pd.concat(o)
def brut(y,g=None,net=False):
    """par joueur : secondes, tentatives et xG avec lui, et sans lui (meme equipe, memes matchs). 'an' et 'dn'."""
    z=seg(y); s=np.ones(len(z['Y']),bool) if g is None else g(z); Y=(net_contexte(z) if net else z['Y'].astype(float))[s]; o=[]
    for nm,P,at in(('an',z['PP'][s],z['dom'][s]),('dn',z['PK'][s],~z['dom'][s])):
        te=np.where(at,z['H'][s],z['A'][s]); k=P.shape[1]; q=pd.DataFrame(dict(game=np.repeat(z['game'][s],k),team=np.repeat(te,k),pid=P.ravel(),sec=np.repeat(Y[:,0],k),tir=np.repeat(Y[:,6],k),xg=np.repeat(Y[:,7],k))).groupby(['game','team','pid'])[['sec','tir','xg']].sum()
        t=pd.DataFrame(dict(game=z['game'][s],team=te,Tsec=Y[:,0],Ttir=Y[:,6],Txg=Y[:,7])).groupby(['game','team']).sum()
        # matchs joues sans une seconde a cette phase : comptent dans 'sans lui'
        pr=pd.read_parquet(L/f'pr_{y}.parquet',columns=['game','team','pid','G']); pr=pr[~pr.G].drop_duplicates(['game','team','pid']).set_index(['game','team','pid']).index; q=q.reindex(q.index.union(pr)).fillna(0).reset_index().merge(t.reset_index(),on=['game','team']); q=q.groupby('pid')[['sec','tir','xg','Tsec','Ttir','Txg']].sum(); q=q[q.sec>0]; q.columns=[nm+'_'+c for c in q.columns]; o.append(q)
    return pd.concat(o,axis=1).fillna(0).assign(season=y).set_index('season',append=True)
def mises(y):
    e=pd.read_parquet(L/f'ev_{y}.parquet',columns=['typ','own','H','sit','p1','p2']); e=e[(e.typ=='faceoff')&e.sit.isin(['1451','1541'])]; hpp=e.sit=='1451'; w_an=(e.own==e.H)==hpp; o={}
    for nm,m in(('an',w_an),('dn',~w_an)): o[nm+'_w']=e.p1[m].value_counts(); o[nm+'_l']=e.p2[m].value_counts()
    q=pd.DataFrame(o).fillna(0); q=q[q.index>0]; q.index.name='pid'; return q.assign(season=y).set_index('season',append=True)
def cum(q): return sum((q.reset_index().assign(season=lambda v:v.season+i).set_index(['pid','season'])*.5**i).reindex(q.index).fillna(0) for i in(0,1,2))
def mesures(ys=range(2010,2027)):
    ys=list(ys); f=LS/'iso.parquet'; I=pd.read_parquet(f) if f.exists() else None
    if I is None or not set(ys)<=set(I.index.get_level_values(1)): I=pd.concat([iso(y) for y in ys]); I.to_parquet(f)
    I=I[I.index.get_level_values(1).isin(ys)]; o={k:I[k] for k in I if k[:2]!='s_'}
    for k in list(o):
        if 'xg' in k: o[k]=o[k][o[k].index.get_level_values(1)>=2012]
    B_=pd.concat([brut(y) for y in ys]); b0=cum(B_); bx=cum(B_[B_.index.get_level_values(1)>=2012]); bn=cum(pd.concat([brut(y,net=True) for y in ys])); m=cum(pd.concat([mises(y) for y in ys]))
    for p,sg in(('an',1),('dn',-1)):
        for c,b in(('tir',b0),('xg',bx)): r=(b[f'{p}_T{c}']-b[f'{p}_{c}'])/(b[f'{p}_Tsec']-b[f'{p}_sec']).clip(lower=600); o[f'{p}_brut_{c}']=sg*(b[f'{p}_{c}']-b[f'{p}_sec']*r)/(b[f'{p}_sec']+3600)
        o[p+'_mises']=(m[p+'_w']+50)/(m[p+'_w']+m[p+'_l']+100)
    o['dn_net_tir']=-(bn.dn_tir-bn.dn_sec*(bn.dn_Ttir-bn.dn_tir)/(bn.dn_Tsec-bn.dn_sec).clip(lower=600))/(bn.dn_sec+3600)   # dn_brut_tir corrige du contexte : la meilleure pour le desavantage
    return o
if __name__=='__main__':
    t0=time.time(); M=mesures(range(int(sys.argv[1]),int(sys.argv[2])+1)); print(len(M),{k:len(v) for k,v in list(M.items())[:3]},round(time.time()-t0))
