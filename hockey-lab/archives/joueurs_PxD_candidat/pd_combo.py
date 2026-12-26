import pandas as pd, numpy as np, sys
from scipy.stats import betabinom
L='/home/claude/lab/'; MODE=sys.argv[1]
P=pd.read_pickle(L+f'pp_all_{MODE}.pkl')[['pid','season','T','M_G','M_A','y_G','y_A','y_n']]
D=pd.read_pickle(L+f'av_pred_{MODE}.pkl')[['pid','season','T','R','y','streak','age','car','pres10','rate','+ absences recentes']].rename(columns={'+ absences recentes':'pD'})
x=D.merge(P,on=['pid','season','T'],how='inner'); x[['y_G','y_A']]=x[['y_G','y_A']].fillna(0)
x['yP']=x.y_G+x.y_A; x['lam']=x.M_G+x.M_A
x['sg']=pd.cut(x.streak,[-1,0,2,9,100],labels=['0','1-2','3-9','10+'])
if MODE=='dev':
    t=x[x.y>0]; f=t.groupby('sg',observed=True).apply(lambda q: q.yP.sum()/(q.y*q.lam).sum()).rename('facteur')
    n=t.groupby('sg',observed=True).size().rename('n'); print('production reelle / prevue (par match joue), selon la serie d absences a la date T :'); print(pd.concat([f,n],axis=1).round(3).to_string())
    f=f/f.loc['0']; print('facteurs relatifs retenus :',f.round(3).to_dict()); f.to_pickle(L+'pd_factors.pkl')
F=pd.read_pickle(L+'pd_factors.pkl'); x['fac']=x.sg.map(F).astype(float)
rng=np.random.default_rng(13); RS=3000; rho=0.19; s=(1-rho)/rho; a_=70
R=x.R.values; p=x.pD.values; lg=x.M_G.values; la=x.M_A.values
N=betabinom.rvs(R,p*s,(1-p)*s,size=(RS,len(x)),random_state=rng)
m=rng.gamma(a_,1/a_,(RS,len(x)))
V={}
V['naive']=rng.poisson(np.tile(R*p*(lg+la),(RS,1)))
V['independants']=rng.poisson(N*lg)+rng.poisson(N*la)
V['facteur commun']=rng.poisson(N*lg*m)+rng.poisson(N*la*m)
fc=x.fac.values; V['+ dependance retour']=rng.poisson(N*lg*m*fc)+rng.poisson(N*la*m*fc)
y=x.yP.values; uq,inv=np.unique(x.pid.values,return_inverse=True)
def ci(v):
    S_=np.bincount(inv,v); N_=np.bincount(inv); b=[S_[i].sum()/N_[i].sum() for i in (rng.integers(0,len(S_),len(S_)) for _ in range(1000))]; return np.percentile(b,[2.5,97.5])
print(f'== {MODE}  joueurs-dates {len(x)} (dont {(x.y==0).mean():.1%} sans match apres T)')
base=None; res={}
for nm,S in V.items():
    mu=S.mean(0); e=np.abs(mu-y); res[nm]=e
    cov=[];wid=[]
    for lv in [0.5,0.8,0.95]:
        lo=np.quantile(S,(1-lv)/2,axis=0,method='lower'); hi=np.quantile(S,1-(1-lv)/2,axis=0,method='higher'); cov.append(((y>=lo)&(y<=hi)).mean()); wid.append((hi-lo).mean())
    # log score de la distribution (frequence empirique lissee)
    lsc=-np.log((np.sum(S==y[None,:],axis=0)+0.5)/(RS+1))
    res[nm+'_ls']=lsc
    print(f'  {nm:20s} MAE {e.mean():.3f} RMSE {np.sqrt(((mu-y)**2).mean()):.3f} biais {np.mean(mu-y):+.3f} | couverture 50/80/95 '+'/'.join(f'{c:.3f}' for c in cov)+' | largeur '+'/'.join(f'{w:.1f}' for w in wid)+f' | log score {lsc.mean():.4f}')
for nm in ['independants','facteur commun','+ dependance retour']:
    lo,hi=ci(res[nm+'_ls']-res['facteur commun_ls']); print(f'  log score {nm} - facteur commun: {np.mean(res[nm+"_ls"]-res["facteur commun_ls"]):+.4f} [{lo:+.4f};{hi:+.4f}]')
x['mu']=V['facteur commun'].mean(0); S=V['facteur commun']
lo=np.quantile(S,0.1,axis=0,method='lower'); hi=np.quantile(S,0.9,axis=0,method='higher'); x['c80']=(y>=lo)&(y<=hi)
for nm,g in [('age',pd.cut(x.age,[0,23,27,31,35,50])),('experience',pd.cut(x.car,[-1,0,100,300,600,5000])),('presence recente',pd.cut(x.pres10,[-.01,.35,.75,.95,1])),('niveau de production prevu (pts/match)',pd.cut(x.lam,[0,.2,.4,.6,.8,2]))]:
    t=x.groupby(g,observed=True).agg(n=('yP','size'),predit=('mu','mean'),reel=('yP','mean'),couv80=('c80','mean'))
    t['MAE']=x.assign(e=(x.mu-x.yP).abs()).groupby(g,observed=True).e.mean(); print('-- facteur commun, par',nm); print(t.round(2).to_string())
