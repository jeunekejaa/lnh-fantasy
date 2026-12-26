from cible import *
from banc import XT,g
M=mesures(range(2010,2020)); y,w,mn,_=T['avantage']; ok=y.notna()&(w>mn)&(D.gp>=20)&(D.season<2020)&(D.isD==0)
z=pd.DataFrame({'an_mult':banc._col(M['an_mult']),'an_propre':banc._col(M['an_propre'])}).join(XT)[ok]; s=np.sqrt(w[ok].values); yy=(y-y[ok].groupby(g).transform('mean'))[ok].values; X=np.c_[z.values]; L2=np.diag(np.full(X.shape[1],50.)); sw=w[ok].values/w[ok].mean(); print('signe conditionnel an_mult, an_propre (buts+passes/60 par ecart type)',np.round(np.linalg.solve(X.T@(sw[:,None]*X)+L2,X.T@(sw*yy))[:2],3))
# repetition : matchs pairs contre impairs, une seule saison
H_=[]; 
for yy in range(2016,2020): a,b=(iso(yy,garde=lambda z:z['game']%2==e,base=yy) for e in(0,1)); H_.append(a.join(b,lsuffix='|0',rsuffix='|1',how='inner'))
q=pd.concat(H_); isd=D.groupby('pid').isD.first(); q['isD']=isd.reindex(q.index.get_level_values(0)).values; rng=np.random.default_rng(2)
for k in [c[:-2] for c in q if c.endswith('|0') and c[:2]!='s_']:
    o=[]
    for d in(0,1):
        t=q[(q.isD==d)&(q[['s_'+k[:2]+'|0','s_'+k[:2]+'|1']].min(axis=1)>2400)]; u=(t[[k+'|0',k+'|1']]-t[[k+'|0',k+'|1']].groupby(level=1).transform('mean')).values; ids,inv=np.unique(t.index.get_level_values(0),return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; bo=[np.corrcoef(u[np.concatenate([gr[i] for i in rng.integers(0,len(gr),len(gr))])].T)[0,1] for _ in range(200)]; o.append('%.2f [%.2f;%.2f] n%d'%(np.corrcoef(u.T)[0,1],*np.percentile(bo,[2.5,97.5]),len(t)))
    print(k,'att',o[0],'def',o[1])
