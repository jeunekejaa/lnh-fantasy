"""v2.2 (sans tirs trop courts) contre v2.1, memes tirs, hors filet desert."""
import pathlib,numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score
V=pathlib.Path(__file__).resolve().parent; R=V.parent; C=['season','game','t','team','shooter','goalie','goal','ev','X','Y','en','sk_for','sk_ag','xg','xg_cal']
a=pd.read_parquet(R/'lab/xg_v2/xg_final.parquet',columns=C); b=pd.read_parquet(V/'lab/xg_v2/xg_final.parquet',columns=C)
a=a[a.season>=2023]; b=b[b.season>=2023]; K=['season','game','t','team','shooter','ev','X','Y']
for d in (a,b): d['n']=d.groupby(K).cumcount()
m=a.merge(b[K+['n','xg','xg_cal']],on=K+['n'],how='left',suffixes=('1','2'),indicator=True); court=m[m._merge=='left_only']; m=m[m._merge=='both']
print('tirs v2.1',len(a),'v2.2',len(b),'communs',len(m),'retires',len(court),'dont buts',int(court.goal.sum()),'| xG retire par saison',court.groupby('season').xg_cal1.sum().round(1).to_dict())
m=m[m.en==0]; ll=lambda p,y:-np.where(y==1,np.log(p),np.log(1-p)); rng=np.random.default_rng(1)
def lire(z,nm):
    y=z.goal.values; d=ll(z.xg2.values,y)-ll(z.xg1.values,y); g=pd.DataFrame(dict(g=z.game.values,d=d)).groupby('g').d.agg(['sum','size']).to_numpy(); B=[(lambda q:q[:,0].sum()/q[:,1].sum())(g[rng.integers(0,len(g),len(g))]) for _ in range(500)]
    print(f'{nm:16s} n={len(z):6d} log loss v2.1 {ll(z.xg1.values,y).mean():.5f} v2.2 {ll(z.xg2.values,y).mean():.5f} ecart {d.mean():+.5f} [{np.percentile(B,2.5):+.5f};{np.percentile(B,97.5):+.5f}] AUC {roc_auc_score(y,z.xg1):.4f} -> {roc_auc_score(y,z.xg2):.4f}')
lire(m,'tous'); [lire(z,str(s)) for s,z in m.groupby('season')]; e=m[(m.sk_for==5)&(m.sk_ag==5)]; lire(e,'5 contre 5'); lire(e[e.season==2026],'5c5 2026-27')
for n,d in (('v2.1',a),('v2.2',b)): d=d[d.en==0]; g=d.groupby('season')[['goal','xg','xg_cal']].sum(); print('niveau xG/buts',n,(g.xg/g.goal).round(3).to_dict(),'recale',(g.xg_cal/g.goal).round(3).to_dict())
o=[d[(d.en==0)&(d.season==2025)].groupby('shooter')[['xg_cal','goal']].agg({'xg_cal':'sum','goal':'size'}) for d in (a,b)]; q=o[0].join(o[1],lsuffix='1',rsuffix='2'); q=q[q.goal1>=100]; q['e']=q.xg_cal2-q.xg_cal1
nm=pd.read_csv(R/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid').joueur; q['nom']=q.index.map(nm); print('\nxG individuel 2025-26 : ecart moyen absolu',round(q.e.abs().mean(),3),'correlation',round(q.xg_cal1.corr(q.xg_cal2),5)); print(pd.concat([q.nsmallest(5,'e'),q.nlargest(5,'e'),q[q.nom=='Cole Caufield']])[['nom','xg_cal1','xg_cal2','e']].round(2).to_string(index=False))
