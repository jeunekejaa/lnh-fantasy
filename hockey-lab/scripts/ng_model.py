import pandas as pd, numpy as np, sys
from sklearn.ensemble import HistGradientBoostingRegressor
L='/home/claude/lab/'; MODE=sys.argv[1]; ALPHAS=[float(a) for a in sys.argv[2].split(',')] if len(sys.argv)>2 else [1e9]
d=pd.read_pickle(L+'ng_data.pkl')
F=list(dict.fromkeys([c for c in d.columns if c.startswith(('e10_','e40_','s_'))]))+['n_car','home','t_x','t_g','o_xa','o_ga','o_gs','b2b']
tests=[2016,2017,2018] if MODE=='dev' else [2021,2022,2023,2024,2025]
out=[]
for s in tests:
    tr=d[(d.season<s)]; te=d[d.season==s].copy()
    tr=tr.sample(min(len(tr),250000),random_state=0)
    for y in ['G','A']:
        mdl=HistGradientBoostingRegressor(loss='poisson',max_iter=300,learning_rate=0.05,max_leaf_nodes=31,min_samples_leaf=200,random_state=0).fit(tr[F],tr[y])
        te['l'+y]=mdl.predict(te[F])
        te['b'+y]=te['e40_'+y].fillna(tr[y].mean())   # reference : rythme lisse (demi-vie 40 matchs)
    mdl=HistGradientBoostingRegressor(loss='poisson',max_iter=300,learning_rate=0.05,max_leaf_nodes=31,min_samples_leaf=200,random_state=0).fit(tr[F],tr.G+tr.A)
    te['lP']=mdl.predict(te[F])
    out.append(te)
x=pd.concat(out); x.to_pickle(L+f'ng_pred_{MODE}.pkl')
yG=(x.G>=1).astype(int).values; yA=(x.A>=1).astype(int).values; yP=((x.G+x.A)>=1).astype(int).values
def ll(p,y): p=np.clip(p,1e-5,1-1e-5); return -(y*np.log(p)+(1-y)*np.log(1-p))
rng=np.random.default_rng(8); u,inv=np.unique(x.dt.values,return_inverse=True)
def ci(v):
    S=np.bincount(inv,v); N=np.bincount(inv); b=[S[i].sum()/N[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(1000))]; return np.percentile(b,[2.5,97.5])
def probs(lg,la,a):
    if a>1e8: return 1-np.exp(-lg),1-np.exp(-la),1-np.exp(-(lg+la))
    return 1-(1+lg/a)**(-a),1-(1+la/a)**(-a),1-(1+(lg+la)/a)**(-a)
print(f'== {MODE} joueurs-matchs {len(x)}')
pdirect=1-np.exp(-x.lP.values); pjoint=1-np.exp(-(x.lG.values+x.lA.values))
v=ll(pdirect,yP)-ll(pjoint,yP); lo,hi=ci(v); print(f'  point : modele direct - conjoint {v.mean():+.5f} [{lo:+.5f};{hi:+.5f}]')
ref=None
for nm,(lg,la) in {'reference (rythme lisse)':(x.bG.values,x.bA.values),'modele':(x.lG.values,x.lA.values)}.items():
    for a in (ALPHAS if nm=='modele' else [1e9]):
        pg,pa,pp=probs(lg,la,a); lab=nm+('' if a>1e8 else f' alpha={a:g}')
        r=[ll(pg,yG),ll(pa,yA),ll(pp,yP)]
        if ref is None: ref=r
        cis=[ci(r[i]-ref[i]) for i in range(3)]
        print(f'  {lab:28s} logloss but {r[0].mean():.4f} passe {r[1].mean():.4f} point {r[2].mean():.4f} | Brier point {np.mean((pp-yP)**2):.4f} | point vs ref {np.mean(r[2]-ref[2]):+.4f} [{cis[2][0]:+.4f};{cis[2][1]:+.4f}] but {np.mean(r[0]-ref[0]):+.4f} [{cis[0][0]:+.4f};{cis[0][1]:+.4f}] passe {np.mean(r[1]-ref[1]):+.4f} [{cis[1][0]:+.4f};{cis[1][1]:+.4f}]')
