# xG v3 : log loss vs v1 et vs MoneyPuck par saison (tous tirs et hors AN), IC bootstrap des matchs. x1000, negatif = v3 meilleur
import pandas as pd, numpy as np
from sklearn.metrics import roc_auc_score
L='/home/claude/lab/'; O=L+'xg_v3/'; K=['game','per','t','shooter','x','y']
def v1f(y): return L+'xg_maison/xg_by_season/2026.pkl' if y==2026 else L+f'maison/xg_by_season/{y}.pkl'
mp=pd.read_pickle(L+'xg_v2/mp_cache.pkl'); mp=mp[~mp.duplicated(['game','per','t','shooter'],keep=False)]
def ll(p,y): p=np.clip(p,1e-6,1-1e-6); return -(y*np.log(p)+(1-y)*np.log(1-p))
rng=np.random.default_rng(0)
def ci(v,games):
    g,iv=np.unique(games,return_inverse=True); S=np.bincount(iv,v); N=np.bincount(iv)
    bs=[S[i].sum()/N[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(1000))]; return np.percentile(bs,[2.5,97.5])*1000
B=[]
for y in range(2013,2027):
    a=pd.read_pickle(O+f'xg_by_season/{y}.pkl'); b=pd.read_pickle(v1f(y))[K+['xg']].rename(columns={'xg':'v1'})
    x=a.merge(b,on=K); x=x[~x.duplicated(K,keep=False)].merge(mp,on=['game','per','t','shooter'],how='left'); B.append(x)
B=pd.concat(B); B['y']=B.game//1000000
# hors AN = pas en avantage numerique (comme ki_07_score) : on a besoin de sk_for/sk_ag -> cache
c=pd.read_pickle(L+'kodo_idees/07_xg_3saisons/shots_compact.pkl')[K+['sk_for','sk_ag']]; c=c[~c.duplicated(K,keep=False)]
c26=pd.read_pickle(L+'xg_maison/shots_2026.pkl')[K+['sk_for','sk_ag']]; c26=c26[~c26.duplicated(K,keep=False)]
c=pd.concat([c[c.game//1000000<2026],c26]); B=B.merge(c,on=K,how='left'); print('sk manquant',B.sk_for.isna().mean())
B['noPP']=B.sk_for<=B.sk_ag
def line(x,lab):
    g=x.goal.values; d=ll(x.xg.values,g)-ll(x.v1.values,g); lo,hi=ci(d,x.game.values)
    s=f'{lab:14s} n={len(x):7d} xGv3/B {x.xg.sum()/g.sum():.3f} v1/B {x.v1.sum()/g.sum():.3f} AUC v3 {roc_auc_score(g,x.xg):.4f} v1 {roc_auc_score(g,x.v1):.4f} | v3-v1 {d.mean()*1000:+.3f} [{lo:+.2f};{hi:+.2f}]'
    xm=x[x.xGoal.notna()]
    if len(xm)>.9*len(x):
        gm=xm.goal.values; d3=ll(xm.xg.values,gm)-ll(xm.xGoal.values,gm); d1=ll(xm.v1.values,gm)-ll(xm.xGoal.values,gm); lo,hi=ci(d3,xm.game.values)
        s+=f' | v3-MP {d3.mean()*1000:+.3f} [{lo:+.2f};{hi:+.2f}] v1-MP {d1.mean()*1000:+.3f}'
    print(s)
for sub in ('tous','horsAN'):
    print(f'\n===== {sub} =====')
    X=B if sub=='tous' else B[B.noPP]
    for y in range(2013,2027): line(X[X.y==y],str(y))
    for lab,ss in (('BLOC 2021-25',range(2021,2026)),('BLOC 2023-25',range(2023,2026)),('BLOC 2021-26',range(2021,2027))): line(X[X.y.isin(ss)],lab)
