"""Talent = ce que la saison SUIVANTE revele. Meme apprentissage pour chaque source ; tests chronologiques (saison y -> y+1, entrainement sur les paires deja completes)."""
import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore'); from sklearn.linear_model import RidgeCV; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline; from paths import *
D=pd.read_parquet(OUT/'portrait.parquet'); D['age']=D.age.fillna(D.age.median()); D['age2']=(D.age-27)**2; D['jeune']=(24-D.age).clip(lower=0); D[D.select_dtypes('number').columns.difference([c for c in D if c.startswith('n_')])]=D[D.select_dtypes('number').columns.difference([c for c in D if c.startswith('n_')])].fillna(0); D['lcar']=np.log1p(D.car); D['un_l']=np.log(D.un)
BOX=['G_60','A1_60','A2_60','toi_ev_m','toi_pp_m','toi_sh_m','pts','isD','age','age2','jeune','lcar']
MP=BOX+['mpF','mpA','mpPct','mpOff','mpRel','mix_60']
NOUS=BOX+['ev_o0','ev_d0','ev_o1','ev_d1','ev_og','ev_dg','rf','ra','of','oa','obf','oba','xev_60','ch_60','fen_60','xpp_60','pp_o0','mult','pc_60','pd_60']
D['y_net']=(D.n_bf-D.n_ba)*3600/D.n_d5; D['y_xnet']=(D.n_xf-D.n_xa)*3600/D.n_d5; D['y_pts']=(D.n_G+D.n_A1+D.n_A2)*3600/D.n_toi; D['y_toi']=D.n_toi/D.n_un/60; D['y_iso']=D.n_so-D.n_sd
mk=lambda:make_pipeline(StandardScaler(),RidgeCV(alphas=[30,100,300,1000,3000]))
def pr(F,y,yrs,wt='n_d5',minw=9000):
    out=pd.Series(np.nan,index=D.index); ok=D[y].notna()&(D[wt]>minw)
    for s in yrs: a=D[ok&(D.season<s)]; te=D.season==s; out[te]=mk().fit(a[F],a[y],ridgecv__sample_weight=a[wt]).predict(D.loc[te,F])
    return out
YR=range(2017,2026)
def wr(a,b,w): a,b=a-np.average(a,weights=w),b-np.average(b,weights=w); return (w*a*b).sum()/np.sqrt((w*a*a).sum()*(w*b*b).sum())
if __name__=='__main__':
    rng=np.random.default_rng(5)
    for y,nm in(('y_net','diff. de BUTS sur la glace 5c5/60'),('y_pts','points/60'),('y_toi','temps de glace/match'),('y_iso','impact isole 5c5 (notre xG)')):
        p={k:pr(F,y,YR) for k,F in(('stats visibles',BOX),('+MoneyPuck',MP),('+NOUS',NOUS))}; ok=D.season.isin(YR)&D[y].notna()&(D.n_d5>9000)
        for sub,m in(('tous',ok),('changent d equipe',ok&(D.n_team!=D.team))):
            z=D[m]; w=z.n_d5.values; r={k:wr(v[m].values,z[y].values,w) for k,v in p.items()}; ids,inv=np.unique(z.pid,return_inverse=True); g=[np.flatnonzero(inv==i) for i in range(len(ids))]; b=[]
            for _ in range(300): i=np.concatenate([g[k] for k in rng.integers(0,len(ids),len(ids))]); b.append(wr(p['+NOUS'][m].values[i],z[y].values[i],w[i])-wr(p['+MoneyPuck'][m].values[i],z[y].values[i],w[i]))
            yrs=sum(wr(p['+NOUS'][m&(D.season==s)],D[y][m&(D.season==s)],D.n_d5[m&(D.season==s)])>wr(p['+MoneyPuck'][m&(D.season==s)],D[y][m&(D.season==s)],D.n_d5[m&(D.season==s)]) for s in YR); print(f'{nm:36s} {sub:18s} n={len(z)} ',' '.join(f'{k} {v:.3f}' for k,v in r.items()),f'| nous-MP {r["+NOUS"]-r["+MoneyPuck"]:+.3f} [{np.percentile(b,2.5):+.3f};{np.percentile(b,97.5):+.3f}] saisons {yrs}/9')
    # une seule statistique, sans apprentissage : laquelle annonce la suite ?
    ok=D.season.isin(YR)&D.y_net.notna()&(D.n_d5>9000)&(D.n_team!=D.team); z=D[ok]; print('\nChangent d equipe, stat brute -> diff. de buts suivant :',{k:round(wr(v[ok].values,z.y_net.values,z.n_d5.values),3) for k,v in {'MP %xG':D.mpPct,'MP %xG relatif':D.mpRel,'impact isole':D.ev_o0-D.ev_d0,'points/match':D.pts}.items()})
    # equipes : somme des joueurs de la saison suivante, valeur connue AVANT
    n=pd.concat([pd.read_parquet(XG/f'jm_{y}.parquet',columns=['season','pid','team','toi_ev']) for y in range(2018,2027)]).groupby(['season','team','pid']).toi_ev.sum().reset_index()
    sq=pd.concat([pd.read_parquet(MV/f'matchs_{y}.parquet') for y in range(2018,2027)]); sq['season']=sq.game//1000000; t=pd.concat([sq[['season','H','hs','as_']].set_axis(['season','team','f','a'],axis=1),sq[['season','A','as_','hs']].set_axis(['season','team','f','a'],axis=1)]).groupby(['season','team']).apply(lambda q:(q.f-q.a).mean()).rename('dg')
    Q=D[['pid','season']].assign(season=D.season+1); 
    for k,F in(('stats visibles',BOX),('MP',MP),('NOUS',NOUS)): Q[k]=pr(F,'y_iso',YR)
    Q['MP_net']=pr(MP,'y_net',YR); Q['NOUS_net']=pr(NOUS,'y_net',YR); e=n.merge(Q,on=['pid','season'],how='left'); c=['stats visibles','MP','NOUS','MP_net','NOUS_net']; e[c]=e[c].fillna(e[c].quantile(.25)); e=e.groupby(['season','team']).apply(lambda q:pd.Series({k:np.average(q[k],weights=q.toi_ev+1) for k in c})).join(t); print('\nEquipes saison suivante (n=%d), correlation avec diff. de buts/match :'%len(e),{k:round(e[k].sub(e.groupby('season')[k].transform('mean')).corr(e.dg),3) for k in c})
