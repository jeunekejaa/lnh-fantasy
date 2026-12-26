"""Derniers controles : fatigue a zone egale ; bruit persistant au banc ; etat laisse centre par equipe ; intervalle de la stabilite ; noms 2019."""
import numpy as np,pandas as pd,json,glob,io,contextlib
from mesure import *
Y=range(2012,2020); m=pd.concat([pd.read_parquet(O/f'm_{y}.parquet') for y in Y]); rng=np.random.default_rng(0); n=len(m); BW=rng.multinomial(n,np.ones(n)/n,300)
for z,nz in ((-1,'def'),(0,'neutre'),(1,'off')):
    for k,s in (('f',1),('g',1)):
        T=[]
        for b in range(5):
            V=m[[f'v{z}_{b}_{k}',f'v{z}_{b}_e']].values; T.append(((BW@V[:,0])/(BW@V[:,1])*3600,V[:,0].sum()/V[:,1].sum()*3600))
        d=T[4][0]-T[1][0]; print(nz,'pour' if k=='f' else 'contre','par age 0-15,15-30,30-45,45-60,60+ :',[round(t[1],2) for t in T],'60+ moins 15-30 : %+.2f [%+.2f;%+.2f]'%(T[4][1]-T[1][1],*np.percentile(d,[2.5,97.5])),'n60+',int(m[f'v{z}_4_n'].sum()))
j=pd.concat([pd.read_parquet(O/f'j_{y}.parquet') for y in Y]); q=j.groupby(['pid','season','pos'])[['tf30','tg30','e30']].sum().reset_index(); q=q[q.e30>15000]; q['r']=(q.tf30-q.tg30)/q.e30*3600; q['r']-=q.groupby(['season','pos']).r.transform('mean')
u=q.merge(q.assign(season=q.season-1),on=['pid','season']); ids,inv=np.unique(u.pid,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; c=lambda i:np.corrcoef(u.r_x.values[i],u.r_y.values[i])[0,1]
bs=[c(np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))])) for _ in range(300)]; lo,hi=np.percentile(bs,[2.5,97.5]); sd=q.r.std(); print('saison a saison %.3f [%.3f;%.3f]'%(c(np.arange(len(u))),lo,hi),'sd observe %.3f'%sd,'sd vrai estime %.3f, plafond %.3f xG/60'%(sd*max(c(np.arange(len(u))),0)**.5,sd*max(hi,0)**.5),'heures/saison %.1f'%(q.e30.median()/3600))
nm={}
for f in glob.glob(str(R/'donnees/nhl_stats/*.json')):
    try:
        v=json.load(open(f,encoding='utf-8')); v=v.get('data',v) if isinstance(v,dict) else v
        for r in v:
            if isinstance(r,dict) and 'playerId' in r and 'skaterFullName' in r: nm[r['playerId']]=r['skaterFullName']
    except Exception: pass
a=q[q.season==2019].sort_values('r'); print('BRUT 2019 bas',[(nm.get(p,p),round(v,2)) for p,v in a[['pid','r']].head(5).values],'haut',[(nm.get(p,p),round(v,2)) for p,v in a[['pid','r']].tail(5).values[::-1]])
from banc import juge,D,cumul
g=pd.concat([pd.read_parquet(f) for f in sorted(O.glob('j_*.parquet'))]); t=g.groupby(['season','team','pos'])
for c_ in ('laisse','recu'): e='n' if c_=='laisse' else 'na'; g['t'+c_]=g[c_]-g[e]*t[c_].transform('sum')/t[e].transform('sum')
g=g.groupby(['pid','season']).sum(numeric_only=True); L_=cumul(g.tlaisse,g.n,300); h=mesures()
print('## etat laisse centre equipe'); juge({'l':L_},cas=('net','attaque','defense')); print('## avec net10'); juge({'l':L_,'h':h['herit_net10']},cas=('net','attaque','defense'))
P=np.unique(D.pid); G=[]
for i in range(25):
    r=np.random.default_rng(i); base=pd.Series(r.normal(size=len(P)),P); s=pd.Series(base.reindex(D.pid).values*.75+r.normal(size=len(D))*.66,L_.index)
    with contextlib.redirect_stdout(io.StringIO()): G.append(juge({'b':s},cas=('net','attaque','defense'),B_=2,silence=True))
G=pd.DataFrame(G); print('bruit persistant (25 tirages) : moyenne, sd, max'); print(G.agg(['mean','std','max']).round(4).to_string())
