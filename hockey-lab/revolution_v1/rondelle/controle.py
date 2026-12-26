"""Controles de la validation EDGE : valeurs aberrantes, rangs, et comparaison ENTRE COEQUIPIERS (equipe-saison retiree)."""
from mesure import *
a=pd.read_parquet(O/'validation.parquet'); a['D']=a.pos=='D'
a['r']=a.eoev-a.oev; print(a.reindex(a.r.abs().sort_values(ascending=False).index).head(5)[['pid','season','pos','eoev','oev','cf','eo','oa']].round(3).to_string())
t=[]
for y in(2022,2023,2024):
    p=pd.read_parquet(L/f'pr_{y}.parquet'); p['s']=p.b-p.a; w=p.groupby(['pid','team']).s.sum().reset_index().sort_values('s').drop_duplicates('pid',keep='last'); t.append(w.assign(season=y)[['pid','season','team']])
a=a.merge(pd.concat(t),on=['pid','season']); rng=np.random.default_rng(2)
def boot(q,c,f):
    ids=q.pid.unique(); gr={i:g.values for i,g in pd.Series(np.arange(len(q))).groupby(q.pid.values)}; X=q[c].values; r=[]
    for b in range(401):
        i=np.arange(len(q)) if b==0 else np.concatenate([gr[k] for k in rng.choice(ids,len(ids))]); r.append(f(X[i]))
    r=np.array(r); return r[0],np.percentile(r[1:]@np.array([1,-1]),[2.5,97.5])
f=lambda x:(np.corrcoef(x[:,0],x[:,2])[0,1],np.corrcoef(x[:,1],x[:,2])[0,1]); c=['oev','cf','eoev']
for n,m in(('att',~a.D),('def',a.D)):
    for nom,g in(('meme saison',['season']),('entre coequipiers',['season','team'])):
        for filt in('tout','sans |ecart|>.10'):
            q=a[m&((a.r.abs()<.10)|(filt=='tout'))].copy(); q[c]=q[c]-q.groupby(g)[c].transform('mean'); p,i=boot(q,c,f); print(n,nom,filt,len(q),'HMM %.3f tirs %.3f ecart %+.3f'%(p[0],p[1],p[0]-p[1]),np.round(i,3))
    q=a[m].copy(); q[c]=q.groupby('season')[c].rank(); p,i=boot(q,c,f); print(n,'rangs','HMM %.3f tirs %.3f'%tuple(p),np.round(i,3))
