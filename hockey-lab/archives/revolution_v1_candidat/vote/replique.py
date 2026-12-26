"""Le signal des jeunes et 'lien_calme' tiennent-ils sur 2015, seule saison du banc jamais regardee ici (le banc commence en 2014) ?"""
import sys,pathlib,json,glob; H=pathlib.Path(__file__).parent; sys.path.insert(0,str(H.parent)); sys.path.insert(0,str(H)); import mesure as m
M=m.mesures(range(2010,2020)); import numpy as np,pandas as pd
import banc as b; D=b.D; rng=np.random.default_rng(4); print('saisons du banc',D.season.min(),D.season.max(),D[D.gp>=20].groupby('season').size().head(6).to_dict())
for per in(range(2015,2016),range(2016,2020)):
    print('BANC',per); b.juge({'lien_calme':M['lien_calme']},cas=('net','defense'),yrs=per); b.juge({'vote_calme':M['vote_calme']},cas=('net','defense'),yrs=per)
    y,w,mn,_=b.T['net']; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(b.g).transform('mean'); sd=y[ok].std()
    for n in('vote_calme','temoin_brut_calme','lien_calme'):
        v=b._col(M[n]); r=pd.Series(np.nan,D.index); e=r.copy()
        for s in per:
            for d in(0,1):
                tr=(D.season<s)&(D.isD==d)&(D.gp>=20); te=(D.season==s)&(D.isD==d)&(D.gp>=20); r[te]=v[te]-b.mk().fit(b.XT[tr],v[tr]).predict(b.XT[te])
                tr=tr&ok; te=te&ok; e[te]=yc[te]-b.mk().fit(b.XT[tr],yc[tr],ridgecv__sample_weight=w[tr]/w[tr].mean()).predict(b.XT[te])
        for a in(22,23,24):
            z=pd.DataFrame(dict(e=e/sd,r=r,w=w,p=D.pid,d=D.isD,s=D.season))[e.notna()&r.notna()&(D.age<=a)]; q=z.groupby(['d','s']).r.rank(pct=True); z=z.assign(c=np.where(q>=.8,1,np.where(q<=.2,-1,0))); co_=np.corrcoef(z.e,z.r)[0,1]; nn=len(z); an={s:round(float(np.average(x.e[x.c==1],weights=x.w[x.c==1])-np.average(x.e[x.c==-1],weights=x.w[x.c==-1])),2) for s,x in z.groupby('s')}; z=z[z.c!=0]
            ids,inv=np.unique(z.p,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; E,W,C=z.e.values,z.w.values,z.c.values
            st=lambda i:np.average(E[i][C[i]==1],weights=W[i][C[i]==1])-np.average(E[i][C[i]==-1],weights=W[i][C[i]==-1]); B=[st(np.concatenate([gr[j] for j in rng.integers(0,len(ids),len(ids))])) for _ in range(400)]
            print(n,'<=',a,'ans n',nn,f'ecart {st(np.arange(len(z))):+.3f} [{np.percentile(B,2.5):+.3f};{np.percentile(B,97.5):+.3f}] corr {co_:+.3f}',an)
N={}
def walk(o):
    if isinstance(o,dict):
        if 'playerId' in o and ('skaterFullName' in o): N[int(o['playerId'])]=o['skaterFullName']
        for x in o.values(): walk(x) if isinstance(x,(dict,list)) else None
    elif isinstance(o,list):
        for x in o: walk(x)
for f in glob.glob(str(m.R/'donnees/nhl_stats/*.json')):
    if '2018' in f or '2019' in f:
        try: walk(json.load(open(f,encoding='utf-8')))
        except Exception as x: print(f[-30:],type(x).__name__)
print('noms',len(N))
P=m.part(2019).groupby('pid').agg(gp=('game','nunique'),isD=('isD','max'))
for n in('vote_calme','vote_enjeu','respect_calme_D','respect_calme'):
    x=M[n].xs(2019,level='season'); x=x[x.index.isin(P.index[P.gp>=40])]
    for d in(0,1) if n!='respect_calme_D' else(0,):
        q=x[x.index.isin(P.index[P.isD==d])].sort_values(); lb=lambda s:', '.join(f'{N.get(i,i)} {a:+.2f}' if abs(a)>.1 else f'{N.get(i,i)} {a:+.3f}' for i,a in s.items()); print(n,'D' if d else 'A','HAUT',lb(q[::-1][:5]),'| BAS',lb(q[:5]))

