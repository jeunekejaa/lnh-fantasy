"""Prevoir la chimie de duos qui n'ont JAMAIS joue ensemble, avec le profil de chacun la saison d'avant. Entraine sur le passe seulement."""
from eff import *
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
rng=np.random.default_rng(2); F=['tirs','qualite','proche','vol','passe','aide_tirs','aide_xg','age_rien'][:7]; PR={}
for y in range(2012,2019):
    e=pd.read_parquet(O/f'eff_{y}.parquet'); j=pd.read_parquet(R/f'lab/xg_v2/jm_{y}.parquet').groupby('pid')[['A1','A2','toi']].sum(); s=e['T']/(e['T']+20000)
    q=pd.DataFrame(dict(tirs=e.own_tirs,qualite=e.own_xg-e.own_tirs*e.own_xg.std()/e.own_tirs.std(),proche=e.own_proche,vol=e.own_vol,passe=((j.A1+j.A2)/(j.toi+15000)).reindex(e.index),aide_tirs=e.mate_tirs,aide_xg=e.mate_xg)); q=q[e['T']>12000]; PR[y+1]=(q-q.groupby(e.isD).transform('mean'))/q.groupby(e.isD).transform('std')
for sx in('1','3'):
    d=pd.read_parquet(O/f'duos{sx}.parquet').sort_values('y'); d['vu']=d.duplicated(['i','j']); d=d[d.y>=2013]; Z=[]
    for y,g in d.groupby('y'):
        a,b=PR[y].reindex(g.i).to_numpy(),PR[y].reindex(g.j).to_numpy(); I,J=np.triu_indices(7); X=np.concatenate([a+b,(a[:,I]*b[:,J]+a[:,J]*b[:,I]),np.abs(a-b)],1); Z.append(X)
    X=np.concatenate(Z); d=d.reset_index(drop=True); ok=~np.isnan(X).any(1)
    for t,nm in((0,'attaquants'),(2,'defenseurs')):
        p=np.full((len(d),2),np.nan); yy=(d.r1/d['T']*3600).to_numpy(); w=d['T'].to_numpy()
        for y in range(2016,2020):
            tr=ok&(d.y<y)&(d.ty==t); te=ok&(d.y==y)&(d.ty==t)
            for c,cols in enumerate((slice(0,7),slice(0,None))): p[te,c]=make_pipeline(StandardScaler(),RidgeCV(np.logspace(1,5,9))).fit(X[tr][:,cols],yy[tr],ridgecv__sample_weight=w[tr]/w[tr].mean()).predict(X[te][:,cols])
        for lab,m in(('jamais ensemble',~d.vu),('deja ensemble',d.vu)):
            i=np.flatnonzero(m&~np.isnan(p[:,0])); r=[]
            for c in(0,1):
                B=[(lambda k:wc(p[k,c],yy[k],w[k]))(rng.choice(i,len(i))) for _ in range(500)]; r.append(f'{wc(p[i,c],yy[i],w[i]):+.3f} [{np.percentile(B,2.5):+.3f};{np.percentile(B,97.5):+.3f}]')
            print(f'prior x{sx} {nm} {lab} n={len(i)} | somme seule r={r[0]} | + complementarite r={r[1]}')
