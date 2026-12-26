"""Note de gardien : qu'est-ce qui annonce les arrets de la saison SUIVANTE ? gardiens.py dev (2015-2019) | conf (2020-2025). Cible : buts evites par 100 tirs non bloques, apres correction du talent des tireurs."""
import sys,pathlib,json; MODE=sys.argv[1]; ICI=pathlib.Path(__file__).resolve().parent; R0=ICI.parent; sys.path.insert(0,str(R0/'talent_v1')); from paths import *; import numpy as np,pandas as pd
X=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','goalie','ev','goal','xg_cal','xg_tal','en','sk_for','sk_ag','reb']); X=X[(X.en==0)&(X.goalie>0)]; l=X.groupby('season')[['goal','xg_cal','xg_tal']].sum(); X['x']=X.xg_cal*X.season.map(l.goal/l.xg_cal); X['xt']=X.xg_tal*X.season.map(l.goal/l.xg_tal); X['cad']=X.ev.isin(['goal','shot-on-goal'])
X['e']=X.x-X.goal; X['et']=X.xt-X.goal; X['dg']=np.select([X.x<.04,X.x<.12],['bas','moy'],'haut'); X['dn']=X.sk_for>X.sk_ag; g=['goalie','season']
Q=X.groupby(g).agg(n=('goal','size'),gp=('game','nunique'),but=('goal','sum'),cad=('cad','sum'),e=('e','sum'),et=('et','sum'),reb=('reb','sum'),x=('x','sum'))
for k in('bas','moy','haut'): z=X[X.dg==k].groupby(g).agg(**{'e_'+k:('et','sum'),'n_'+k:('et','size'),'x_'+k:('x','sum')}); Q=Q.join(z)
Q=Q.join(X[X.dn].groupby(g).agg(e_dn=('et','sum'),n_dn=('et','size'))).join(X[~X.dn].groupby(g).agg(e_eg=('et','sum'),n_eg=('et','size'))); r=X.groupby(['goalie','season','game']).et.sum().rename('m').reset_index(); Q=Q.join(r.groupby(g).m.std().rename('irr')); Q=Q.fillna(0).reset_index()
def bio(p):
    f=R0/f'donnees/bios3/{p}.json'
    try: b=pd.Timestamp(json.loads(f.read_text()).get('b')); return b.year+b.month/12
    except Exception: return np.nan
nb={p:bio(p) for p in Q.goalie.unique()}; Q['age']=Q.season+.8-Q.goalie.map(nb); print('ages connus',f'{Q.age.notna().mean():.0%}')
def cum(c,dec,h=20):                                                          # somme des saisons connues, la plus recente pese le plus
    return sum((Q[['goalie','season',c]].assign(season=Q.season+k).set_index(g)[c]*dec**k).reindex(pd.MultiIndex.from_frame(Q[g])).fillna(0).values for k in range(h))
sv=Q.groupby('season')[['but','cad']].sum(); Q['svm']=Q.season.map(1-sv.but/sv.cad)
n=Q.set_index(g); nx=pd.MultiIndex.from_arrays([Q.goalie,Q.season+1]); Q['y']=(100*n.et/n.n).reindex(nx).values; Q['wy']=n.n.reindex(nx).fillna(0).values; Q.loc[Q.season==2025,'wy']*=(n.n.reindex(nx).values[Q.season==2025]>0)
tau=lambda c,m,d,K:100*cum(c,d)/(cum(m,d)+K)
V={'pourcentage d arrets':100*((1-Q.but/Q.cad.clip(lower=1))-Q.svm),'arrets, 3 ans prudent':100*cum('ecs',.7,3)/(cum('cad',.7,3)+1000) if 'ecs' in Q else None,'buts evites, 1 an':100*Q.et/Q.n}
Q['ecs']=(1-Q.svm)*Q.cad-Q.but; V['arrets, 3 ans prudent']=100*cum('ecs',.7,3)/(cum('cad',.7,3)+1000)
for d in(.5,.7,.85,1.):
    for K in(500,1500,3000,6000,12000): V[f'evites m{d} K{K}']=tau('et','n',d,K)
F=pd.DataFrame({'tot':tau('et','n',.7,3000),'recent':tau('et','n',.3,2000),'car':tau('et','n',1.,6000),'bas':tau('e_bas','n_bas',.7,2000),'moy':tau('e_moy','n_moy',.7,2000),'haut':tau('e_haut','n_haut',.7,1500),'dn':tau('e_dn','n_dn',.7,1000),'eg':tau('e_eg','n_eg',.7,3000),'reb':-100*cum('reb',.7)/(cum('n',.7)+500),'charge':Q.gp,'lcar':np.log1p(cum('n',1.)),'irr':Q.irr,'age':Q.age.fillna(Q.age.median()),'age2':(Q.age.fillna(Q.age.median())-28)**2},index=Q.index); F['sv3']=V['arrets, 3 ans prudent']
FAM={'buts evites':['tot','recent','car'],'danger':['bas','moy','haut'],'situation':['dn','eg'],'retours':['reb'],'charge':['charge','lcar'],'regularite':['irr'],'age':['age','age2'],'arrets':['sv3']}
from sklearn.linear_model import RidgeCV; from sklearn.pipeline import make_pipeline; from sklearn.preprocessing import StandardScaler
SEL=(Q.n>=600)&(Q.wy>=600)
def app(cs,ys):
    o=pd.Series(np.nan,Q.index)
    for s in ys: a=SEL&(Q.season<s); t=Q.season==s; o[t]=make_pipeline(StandardScaler(),RidgeCV(alphas=[30,100,300,1000,3000])).fit(F.loc[a,cs],Q.y[a],ridgecv__sample_weight=Q.wy[a]/Q.wy[a].mean()).predict(F.loc[t,cs])
    return o
YR=range(2015,2020) if MODE=='dev' else range(2020,2026); m=SEL&Q.season.isin(YR); h=Q.season[m]; w=Q.wy[m].values; ce=lambda s:(lambda z:(z-(z*w).groupby(h).transform('sum')/pd.Series(w,z.index).groupby(h).transform('sum')).values)(pd.Series(np.asarray(s),Q.index)[m]); yy=ce(Q.y); co=lambda a,i=slice(None):(w[i]*a[i]*yy[i]).sum()/np.sqrt((w[i]*a[i]**2).sum()*(w[i]*yy[i]**2).sum()); print(MODE,'gardiens-saisons',m.sum())
T=[c for v in FAM.values() for c in v]; V['appris, tout']=app(T,YR)
for k in FAM: V[f'appris, sans {k}']=app([c for c in T if c not in FAM[k]],YR); V[f'appris, {k} seul']=app(FAM[k],YR)
R={k:co(ce(v)) for k,v in V.items()}; 
for k,v in sorted(R.items(),key=lambda z:-z[1]): print(f'{k:28s} {v:.3f}')
if MODE=='conf':
    c=json.loads((ICI/'reglages.json').read_text())['choix']; rng=np.random.default_rng(4); ids,inv=np.unique(Q.goalie[m],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; B=[np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(1000)]; a=ce(V[c]); s0=[co(a,i) for i in B]; print(f'CHOIX {c} {co(a):.3f} [{np.percentile(s0,2.5):.3f};{np.percentile(s0,97.5):.3f}]')
    for k in('pourcentage d arrets','arrets, 3 ans prudent','buts evites, 1 an'): b=ce(V[k]); d=[co(a,i)-co(b,i) for i in B]; print(f'  contre {k}: {co(a)-co(b):+.3f} [{np.percentile(d,2.5):+.3f};{np.percentile(d,97.5):+.3f}]')
    pe=(w*a*yy).sum()/(w*a*a).sum(); print('pente (1 = bonne echelle)',round(pe,2))