"""Plafond : quelle part de la cible (relatif avec/sans le joueur) est reproductible ? Matchs pairs vs impairs d'une meme saison, 2016-2020 (= cibles du DEV)."""
import numpy as np,pandas as pd; from paths import *
R=[]
for y in range(2016,2021):
    J=pd.read_parquet(XG/f'jm_{y}.parquet',columns=['game','pid','team','home','pos']); J=J[J.pos!='G']; S=pd.read_parquet(MV/f'seq_{y}.parquet'); S=S[(S.gh==1)&(S.ga==1)&(S.nh==5)&(S.na==5)]; V=['bh','ba','xh','xa']; T=S.groupby('game')[['dur']+V].sum()
    L=pd.concat([S[['game',f'{p}{i}','dur',*c]].set_axis(['game','pid','d','bf','bc','xf','xc'],axis=1) for p,c in(('h',('bh','ba','xh','xa')),('a',('ba','bh','xa','xh'))) for i in range(5)]).groupby(['game','pid']).sum()
    J=J.merge(L,left_on=['game','pid'],right_index=True).merge(T.add_prefix('T'),left_on='game',right_index=True); s=np.where(J.home==1,1,-1); J['tb']=s*(J.Tbh-J.Tba); J['tx']=s*(J.Txh-J.Txa); J=J.sort_values('game'); J['h']=J.groupby('pid').cumcount()%2
    g=J.groupby(['pid','h'])[['d','bf','bc','xf','xc','Tdur','tb','tx']].sum(); o=g.Tdur-g.d
    g['b']=((g.bf-g.bc)/g.d-(g.tb-g.bf+g.bc)/o)*3600; g['x']=((g.xf-g.xc)/g.d-(g.tx-g.xf+g.xc)/o)*3600; u=g[['d','b','x']].unstack(); u=u[(u.d.sum(axis=1)>9000)].dropna(); R.append(pd.DataFrame(dict(w=u.d.sum(axis=1),b0=u.b[0],b1=u.b[1],x0=u.x[0],x1=u.x[1])))
R=pd.concat(R,ignore_index=True)
def wr(a,b,w): a,b=a-np.average(a,weights=w),b-np.average(b,weights=w); return (w*a*b).sum()/np.sqrt((w*a*a).sum()*(w*b*b).sum())
rng=np.random.default_rng(0)
for k,n,obt in(('b','BUTS relatifs',.300),('x','xG relatif (notre xG, proche de la cible MP)',.375)):
    f=lambda q:(lambda r:np.sqrt(max(2*r/(1+r),0)))(wr(q[k+'0'].values,q[k+'1'].values,q.w.values)); b=[f(R.iloc[rng.integers(0,len(R),len(R))]) for _ in range(300)]; print(f'{n:46s} n={len(R)} moitie-moitie r={wr(R[k+"0"],R[k+"1"],R.w):.3f} | plafond de correlation {f(R):.3f} [{np.percentile(b,2.5):.3f};{np.percentile(b,97.5):.3f}] | MoneyPuck obtient {obt}')
