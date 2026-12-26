"""mesures() -> dict nom -> Series (pid, season), 2012-2026 (2010-2011 : pas de xG ni de saison d'avant pour apprendre). Ne juge rien.
Lancer base.py avant. Toutes les mesures : par 60 min a 5 contre 5, signe + = bon pour le joueur.
Effet isole (ridge, une saison) sur 4 sorties : xg = buts attendus ; ch = xG + changement de la valeur du futur ; st = valeur moyenne du futur ; go = buts."""
import sys,pathlib,numpy as np,pandas as pd,scipy.sparse as sp
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent)); from base import O
SORT=['xg','ch','st','go']; LAM=1000  # minutes de prudence (valeur passee au banc)
def lire(y):
    g=pd.read_parquet(O/f'seg_{y}.parquet'); g['w']=(g.b-g.a)/3600.; g=g[g.w>0]; return g
def sorties(g):
    out={}
    for t in 'ha': out[t]=np.column_stack([g['xg'+t],g['xg'+t]+g['e'+t]-g['s'+t],g['j'+t],g['go'+t]]).astype(float)
    return out
def rapm(g,lam_min=(300,)):
    """attaque et defense de chaque joueur. lam_min : prudence en minutes. Renvoie {lam: DataFrame pid x (o_*,d_*)}"""
    h=g[[f'h{i}' for i in range(5)]].values; v=g[[f'v{i}' for i in range(5)]].values; ids,inv=np.unique(np.r_[h.ravel(),v.ravel()],return_inverse=True); n=len(g); P=len(ids); hi=inv[:5*n].reshape(n,5); vi=inv[5*n:].reshape(n,5); w=g.w.values; S=sorties(g)
    r=np.repeat(np.arange(n),5); one=np.ones(5*n); H=sp.csr_matrix((one,(r,hi.ravel())),(n,P)); W=sp.csr_matrix((one,(r,vi.ravel())),(n,P))
    sd=np.clip(g.sd.values,-2,2);
    def cov(home):
        s=sd if home else -sd; a,b=('h','a') if home else ('a','h'); return np.column_stack([np.ones(n),np.full(n,float(home))]+[(s==k)*1. for k in (-2,-1,1,2)]+[g['s'+a].values*1./np.maximum(w*3600,5)*40,g['s'+b].values*1./np.maximum(w*3600,5)*40])
    X=sp.vstack([sp.hstack([H,W,sp.csr_matrix(cov(1))]),sp.hstack([W,H,sp.csr_matrix(cov(0))])]).tocsr(); ww=np.r_[w,w]; Y=np.vstack([S['h'],S['a']])  # Y deja multiplie par la duree
    A=(X.T@X.multiply(ww[:,None]).tocsr()).toarray(); B=X.T@Y; toi=np.asarray((H+W).T@w).ravel()*60; k=X.shape[1]-2*P; res={}
    for lam in lam_min:
        D_=np.r_[np.full(2*P,lam/60.),np.full(k,1e-6)]; be=np.linalg.solve(A+np.diag(D_),B); d=pd.DataFrame(np.column_stack([be[:P],-be[P:2*P]]),index=ids,columns=['o_'+s for s in SORT]+['d_'+s for s in SORT]); d['toi']=toi; res[lam]=d
    return res
def gestes(y):
    """valeur nette des gestes 5c5 de chaque joueur : somme du changement de valeur (sans les buts), par famille, auteur (+) et victime (-)."""
    a=pd.read_parquet(O/f'act_{y}.parquet'); a=a[(a.sit=='1551')&a.s.ne(0)&a.beh.notna()&a.typ.isin(['faceoff','hit','giveaway','takeaway','shot-on-goal','missed-shot','blocked-shot'])]
    dv=((a.afh-a.afa)-(a.beh-a.bea))*a.s; f=a.typ.map({'faceoff':'mj','hit':'coup','giveaway':'rond','takeaway':'rond','shot-on-goal':'tir','missed-shot':'tir','blocked-shot':'tir'})
    q=pd.concat([pd.DataFrame(dict(pid=a.p1,f=f,v=dv)),pd.DataFrame(dict(pid=a.p2,f=f+'_v',v=-dv))[a.typ.isin(['faceoff','hit','blocked-shot'])]]); q=q[q.pid>0]
    return q.groupby(['pid','f']).v.sum().unstack(fill_value=0)
def saisons(ys=range(2012,2027),lam=1000):
    c=O/f'effets_{lam}.parquet'
    if c.exists(): z=pd.read_parquet(c);
    else:
        L=[]
        for y in ys:
            d=rapm(lire(y),(lam,))[lam]; d=d.join(gestes(y).add_prefix('g_')).fillna(0); d['season']=y; d.index.name='pid'; L.append(d.reset_index())
        z=pd.concat(L).fillna(0).set_index(['pid','season']); z.to_parquet(c)
    return z
def _c3(num,den,k=0.,oubli=.5):
    """3 saisons, poids 1, .5, .25 ; k minutes de prudence vers 0. Seulement le passe et la saison finie."""
    q=pd.DataFrame(dict(n=num,d=den)).reset_index(); s=None
    for i in (0,1,2):
        u=q.assign(season=q.season+i).set_index(['pid','season'])*oubli**i; s=u if s is None else s.add(u,fill_value=0)
    s=s.reindex(num.index); return s.n/(s.d+k)
def mesures(lam=1000,k=300):
    z=saisons(lam=lam); m={}
    for c in [a+b for a in ('o_','d_') for b in SORT]: m['fut_'+c]=_c3(z[c]*z.toi,z.toi)
    for s in SORT: m['fut_net_'+s]=m['fut_o_'+s]+m['fut_d_'+s]
    for c in [c for c in z if c.startswith('g_')]: m['fut_'+c]=_c3(z[c]*60,z.toi,k)
    m['fut_g_tot']=sum(m[c] for c in list(m) if c.startswith('fut_g_')); return m
if __name__=='__main__':
    for k,v in mesures().items(): print(k,len(v),v.std().round(4))
