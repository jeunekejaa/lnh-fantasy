"""DEV (2016-2019 seulement, sans cotes) : quelles familles aident a predire le gagnant ? Entrainement : saisons passees depuis 2013."""
import sys,numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression,RidgeCV,Ridge; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
from scipy.stats import norm
from paths import OUT
def diffs(F):
    c=[k[2:] for k in F if k.startswith('h_')]; D=pd.DataFrame({k:F['h_'+k]-F['v_'+k] for k in c if k not in('tz','route')}); D[['tz','route']]=F[['v_tz','v_route']].values; D['htz']=F.h_tz
    return pd.concat([F[['game','season','date','home','away','win','marge','fin']],D],axis=1)
D=diffs(pd.read_parquet(OUT/'traits.parquet')); D=D[D.season>=2013].reset_index(drop=True)
CAL=['rep','b2b','c4','c7','tz','htz','route','gb2b']; BASE=['lx','lb','lt','lg']; BAS2=BASE+['cx','ct','cg','lpp','lpk','lpt']
def LU(p): return [f'{p}_{k}' for k in('eo','ed','po','pd','ix','a1','a2','fin','pc','pdr')]
SETS={'equipe xG+buts':BASE,'+calendrier':BASE+CAL,'+gardien':BASE+CAL+['gk'],'+gardien (prudent)':BASE+CAL+['gkc'],'equipe complet':BAS2+CAL+['gkc'],
 'joueurs seuls (r)':LU('r')+CAL+['gkc'],'equipe+joueurs matin (e)':BASE+CAL+['gkc']+LU('e'),'equipe+joueurs soir (r)':BASE+CAL+['gkc']+LU('r'),'idem + ridge1/buts':BASE+CAL+['gkc']+LU('r')+['r_eo1','r_ed1','r_ego','r_egd','r_pog'],'tout':BAS2+CAL+['gkc','gk']+LU('r')+['r_eo1','r_ed1','r_ego','r_egd','r_pog','r_neuf']}
def fp(tr,te,c,kind,C=.02):
    if kind=='log': return make_pipeline(StandardScaler(),LogisticRegression(C=C,max_iter=500)).fit(tr[c],tr.win).predict_proba(te[c])[:,1]
    y=tr.marge.where(tr.marge.abs()<=1,np.sign(tr.marge)*(1+.6*(tr.marge.abs()-1))).clip(-4,4); y=np.where(tr.fin=='REG',y,.35*np.sign(y)); m=make_pipeline(StandardScaler(),Ridge(alpha=1500)).fit(tr[c],y); z,zt=m.predict(tr[c]),m.predict(te[c]); l=LogisticRegression(C=100).fit(z[:,None],tr.win); return l.predict_proba(zt[:,None])[:,1]
br=lambda p,y:(p-y)**2
def ev(T,sets,kinds=('log','marge')):
    out={}
    for n,c in sets.items():
        for k in kinds: out[(n,k)]=np.concatenate([fp(D[D.season<y],D[D.season==y],c,k) for y in T])
    return out
if __name__=='__main__':
    T=[2016,2017,2018,2019]; te=D[D.season.isin(T)].sort_values('season',kind='stable'); y=te.win.values; o=ev(T,SETS); ref=br(o[('equipe xG+buts','log')],y); rng=np.random.default_rng(0); u,i=np.unique(te.date.values,return_inverse=True); N=np.bincount(i); B=[rng.integers(0,len(N),len(N)) for _ in range(1000)]
    print('matchs',len(y),'| domicile seul',round(br(y.mean(),y).mean(),5))
    for (n,k),p in o.items(): d=br(p,y)-ref; s=np.bincount(i,d); l,h=np.percentile([s[b].sum()/N[b].sum() for b in B],[2.5,97.5]); print(f'{n:28s} {k:5s} Brier {br(p,y).mean():.5f} vs base {d.mean():+.5f} [{l:+.5f};{h:+.5f}] ll {-np.log(np.where(y==1,p,1-p)).mean():.5f} gagnants {((p>.5)==y).mean():.3f}')
