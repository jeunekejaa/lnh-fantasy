"""(c) joueurs plus aimes des entraineurs que leurs stats : font-ils mieux que prevu la saison suivante ? + noms 2019."""
import sys,pathlib; H=pathlib.Path(__file__).parent; sys.path.insert(0,str(H.parent)); sys.path.insert(0,str(H)); import mesure as m
M=m.mesures(range(2010,2020)); import numpy as np,pandas as pd
import banc as b; D=b.D; key=b.key; rng=np.random.default_rng(3); yrs=range(2016,2020)
RV={}
for n in('vote_calme','vote_enjeu','respect_calme_D','respect_calme'):
    v=b._col(M[n]); r=pd.Series(np.nan,D.index)
    for s in yrs:
        for d in(0,1):
            tr=(D.season<s)&(D.isD==d)&(D.gp>=20); te=(D.season==s)&(D.isD==d)&(D.gp>=20); r[te]=v[te]-b.mk().fit(b.XT[tr],v[tr]).predict(b.XT[te])
    RV[n]=r
for k in('net','defense','attaque','chances'):
    y,w,mn,_=b.T[k]; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(b.g).transform('mean'); e=pd.Series(np.nan,D.index)
    for s in yrs:
        for d in(0,1): tr=ok&(D.season<s)&(D.isD==d); te=ok&(D.season==s)&(D.isD==d); e[te]=yc[te]-b.mk().fit(b.XT[tr],yc[tr],ridgecv__sample_weight=w[tr]/w[tr].mean()).predict(b.XT[te])
    sd=y[ok&D.season.isin(yrs)].std()
    for n,r in RV.items():
        o=[]
        for lab,f in(('tous',D.gp>=20),('23 ans et moins',D.age<=23)):
            z=pd.DataFrame(dict(e=e/sd,r=r,w=w,p=D.pid,d=D.isD,s=D.season))[e.notna()&r.notna()&f]; q=z.groupby(['d','s']).r.rank(pct=True); z['c']=np.where(q>=.8,1,np.where(q<=.2,-1,0)); z=z[z.c!=0]
            ids,inv=np.unique(z.p,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; E,W,C=z.e.values,z.w.values,z.c.values
            st=lambda i:np.average(E[i][C[i]==1],weights=W[i][C[i]==1])-np.average(E[i][C[i]==-1],weights=W[i][C[i]==-1]); B=[st(np.concatenate([gr[j] for j in rng.integers(0,len(ids),len(ids))])) for _ in range(300)]
            o.append(f'{lab} n={len(z)} {st(np.arange(len(z))):+.3f} [{np.percentile(B,2.5):+.3f};{np.percentile(B,97.5):+.3f}]')
        print(k,n,'aimes - mal aimes (ecarts-types) :',' | '.join(o),flush=True)
nc=[c for c in D.columns if str(c).lower() in('nom','name','joueur','skaterfullname')]; print('colonnes nom',nc)
N=D.drop_duplicates('pid',keep='last').set_index('pid')[nc[0]] if nc else None
P=pd.concat([m.part(y) for y in(2019,)]).groupby('pid').agg(gp=('game','nunique'),isD=('isD','max'))
for n in('vote_calme','vote_enjeu','respect_calme_D','respect_calme'):
    x=M[n].xs(2019,level='season'); x=x[x.index.isin(P.index[P.gp>=40])]
    for d in(0,1):
        q=x[x.index.isin(P.index[P.isD==d])].sort_values(); lb=lambda s:[(N.get(i,i) if N is not None else i,round(float(a),3)) for i,a in s.items()]; print(n,'D' if d else 'A','haut',lb(q[::-1][:5]),'bas',lb(q[:5]))
