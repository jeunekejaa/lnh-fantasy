from cible import *
M=mesures(range(2010,2020)); W=I55()
for k in CD: y,w,mn,_=T[k]; print(k,'n lignes 2016-19',int((y.notna()&(w>mn)&(D.gp>=20)&D.season.isin(range(2016,2020))).sum()),'ecart type tirs/60',round(y.std(),2))
# plafond
pa=[]; rng=np.random.default_rng(1)
P=pd.concat([rel(brut(y,lambda z:z['game']%2==0))[0]['tir'].rename('a').to_frame().assign(ax=lambda q:rel(brut(y,lambda z:z['game']%2==0))[0]['xg']) for y in range(2017,2021)]) if 0 else None
MM=MIN; MIN=1800; import cible; cible.MIN=1800
for y in range(2017,2021):
    h=[]
    for e in(0,1): b=brut(y,lambda z:z['game']%2==e); v,s=rel(b); h.append(pd.DataFrame(v).assign(s=s))
    q=h[0].join(h[1],lsuffix='0',rsuffix='1').dropna().reset_index(); pa.append(q)
cible.MIN=MM; q=pd.concat(pa); isd=(D.groupby('pid').isD.first()); q['isD']=isd.reindex(q.pid).values; q=q.dropna()
for c in('tir','xg'):
    for d in(0,1):
        z=q[q.isD==d]; u=[(z[c+e]-z.groupby('season')[c+e].transform('mean')).values for e in'01']; w=np.minimum(z.s0,z.s1).values; f=lambda i:(w[i]*u[0][i]*u[1][i]).sum()/np.sqrt((w[i]*u[0][i]**2).sum()*(w[i]*u[1][i]**2).sum()); ids,inv=np.unique(z.pid,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; r=f(slice(None)); bo=np.percentile([f(np.concatenate([gr[i] for i in rng.integers(0,len(gr),len(gr))])) for _ in range(300)],[2.5,97.5]); pl=lambda r:np.sqrt(max(0,2*r/(1+r))); print('plafond',c,'D' if d else 'A','n',len(z),'moities r %.3f'%r,'plafond %.2f [%.2f;%.2f]'%(pl(r),pl(bo[0]),pl(bo[1])))
print('## bruit'); juge({'bruit':pd.Series(np.random.default_rng(0).normal(size=len(D)),key)},cas=CD)
print('## avantage'); AN=[k for k in M if k[:2]=='an']
for k in AN: juge({k:M[k]},cas=('avantage',))
juge({k:M[k] for k in AN if 'brut' not in k},cas=('avantage',))
