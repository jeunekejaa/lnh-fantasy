"""Question centrale : le xG maison donne-t-il de meilleures projections de joueurs que celui de MoneyPuck ?
Protocole de scripts/pp_build.py + pp_model.py (modele P) ; memes joueurs, memes dates, memes hyperparametres ; seule la source du xG change."""
import sys, warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from sklearn.ensemble import HistGradientBoostingRegressor
from paths import LAB, OUT; from post import post
MODE=sys.argv[1]; T={'dev':[2016,2017,2018],'conf':[2021,2022,2023,2024,2025]}[MODE]
m=pd.read_pickle(LAB/'mp_games.pkl'); m=m[(m.season>=2012)&(m.season<=max(T))]; m['gameId']=m.gameId.astype(int)
J=pd.concat([pd.read_parquet(OUT/f'jm_{y}.parquet') for y in range(2012,max(T)+1)]); dt=pd.to_datetime(J.drop_duplicates('game').set_index('game').date); m['dt']=m.gameId.map(dt); m=m[m.dt.notna()]
s=post(range(2012,max(T)+1)); s['pp']=s.sk_for>s.sk_ag
ix=s.groupby(['shooter','game']).agg(nx=('xg_cal','sum')).join(s[s.pp].groupby(['shooter','game']).xg_cal.sum().rename('nxpp')).join(s.groupby(['shooter','game']).size().rename('fen'))
def onice(P): L=pd.concat([s[['game','xg_cal','goal',f'{P}{i}']].rename(columns={f'{P}{i}':'pid'}) for i in range(6)]); return L[L.pid>0].groupby(['pid','game']).xg_cal.sum()
key=pd.MultiIndex.from_arrays([m.pid.astype('int64'),m.gameId]); g=lambda q:q.reindex(key).fillna(0).values
m=m.assign(G=m.I_F_goals__all,A1=m.I_F_primaryAssists__all,A2=m.I_F_secondaryAssists__all,ixg=m.I_F_xGoals__all,sog=m.I_F_shotsOnGoal__all,toi=m.icetime__all/60,pp=m.icetime__5on4/60,onF=m.OnIce_F_xGoals__all,onGF=m.OnIce_F_goals__all,nx=g(ix.nx),nxpp=g(ix.nxpp),fen=g(ix.fen),nonF=g(onice('F'))); m['A']=m.A1+m.A2
print('accord par match avec MP : ixG r=%.3f, xG sur la glace r=%.3f'%(np.corrcoef(m.nx,m.ixg)[0,1],np.corrcoef(m.nonF,m.onF)[0,1]))
C=['G','A','A1','A2','ixg','sog','toi','pp','onF','onGF','nx','nxpp','fen','nonF']; R=[]
for y in range(2014,max(T)+1):
    ms=m[m.season==y].sort_values('dt'); pr=[m[m.season==y-k].groupby('pid')[C].sum().assign(gp=m[m.season==y-k].groupby('pid').size()) for k in(1,2)]
    for yo,mo in((0,11),(0,12),(1,1),(1,2),(1,3)):
        D=pd.Timestamp(y+yo,mo,1); b=ms[ms.dt<D]; a=ms[ms.dt>=D]
        if not len(a) or not len(b): continue
        x=b.groupby('pid')[C].sum().assign(gp=b.groupby('pid').size()); x=x[x.gp>=5].add_prefix('c_').join(pr[0].add_prefix('p_')).join(pr[1].add_prefix('q_')).join(b.groupby('pid').tail(10).groupby('pid')[C].sum().add_prefix('l_')).join(a.groupby('pid')[['G','A']].sum().assign(n=a.groupby('pid').size()).add_prefix('y_')); R.append(x.assign(season=y,mois=mo).reset_index())
d=pd.concat(R,ignore_index=True); d=d[d.y_n.notna()].copy()
for p in('c_','p_','q_'):
    for k in C: d[p+k+'_pg']=d[p+k].fillna(0)/d[p+'gp'].fillna(0).replace(0,np.nan)
for k in C: d['l_'+k+'_pg']=d['l_'+k]/10
com=['G','A','A1','A2','sog','toi','pp','onGF']; SRC={'sans xG':com,'MoneyPuck':com+['ixg','onF'],'maison':com+['nx','nonF'],'maison enrichi':com+['nx','nonF','nxpp','fen']}
def run(a):
    n,y,t,seed=a; F=[p+k+'_pg' for p in('c_','p_','q_','l_') for k in SRC[n]]+['c_gp','p_gp','q_gp','mois']; tr=d[(d.season<y)&(d.season!=2019)]; te=d[d.season==y]
    h=HistGradientBoostingRegressor(loss='poisson',max_iter=300,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=40,max_features=.5,random_state=seed).fit(tr[F],tr['y_'+t]/tr.y_n,sample_weight=tr.y_n); return n,t,te.index,h.predict(te[F])
jobs=[(n,y,t,k) for n in SRC for y in T for t in 'GA' for k in range(3)]
for n in SRC:
    for t in 'GA': d[f'{n}|{t}']=0.
with ThreadPoolExecutor(2) as ex:
    for n,t,i,p in ex.map(run,jobs): d.loc[i,f'{n}|{t}']+=p/3
x=d[d.season.isin(T)]; rng=np.random.default_rng(4); u,inv=np.unique(x.pid.values,return_inverse=True); N=np.bincount(inv); B=[rng.integers(0,len(N),len(N)) for _ in range(1000)]
dev=lambda mu,y:2*(np.where(y>0,y*np.log(np.maximum(y,1e-12)/mu),0)-(y-mu))
for t in('G','A','P'):
    Y=(x.y_G+x.y_A if t=='P' else x['y_'+t]).values; o={n:(x.y_n*(x[f'{n}|G']+x[f'{n}|A'] if t=='P' else x[f'{n}|{t}'])).values for n in SRC}; r=dev(o['MoneyPuck'],Y); print(f'-- {MODE} {t} : reste de saison, {len(x)} projections')
    for n,q in o.items(): v=dev(q,Y)-r; S=np.bincount(inv,v); l,h=np.percentile([S[j].sum()/N[j].sum() for j in B],[2.5,97.5]); w=sum(v[x.season.values==y].mean()<0 for y in T); print(f'   {n:15s} MAE {np.abs(q-Y).mean():.4f} deviance {dev(q,Y).mean():.4f} vs MP {v.mean():+.4f} [{l:+.4f};{h:+.4f}] saisons gagnees {w}/{len(T)}')
