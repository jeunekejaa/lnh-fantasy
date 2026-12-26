"""Recherche de percees : idees testees sur 2016-2019 (dev), relues sur 2020-2025 (conf). Tout est montre, meme les echecs. percees.py dev|conf
1 Memoire : combien d'annees garder (cases) ? 2 Double regard : moyenne de l'equation et du modele isole. 3 Interactions : arbres de decision. 4 Attaque et defense apprises ensemble. 5 Duel de duos : partenaires habituels retires."""
import sys,pathlib; QUAND=sys.argv[1]; R0=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R0/'cases_v1')); sys.argv=['x','dev']; from positif import *; import lightgbm as lgb; EXTRA=['isD','toi_ev_m','toi_pp_m','toi_sh_m']
YR=range(2016,2020) if QUAND=='dev' else range(2020,2026); TOUT=list(F.columns); XT=pd.concat([F[TOUT],D[EXTRA]],axis=1)
rk=lambda s:s.groupby(g).transform(lambda q:(q-q.mean())/q.std())
co=lambda z,i=slice(None):(lambda p,t,w:(w*p*t).sum()/np.sqrt((w*p*p).sum()*(w*t*t).sum()))(z.p.values[i],z.y.values[i],z.w.values[i]); rng=np.random.default_rng(6)
for k in('chances','finition','passes','avantage','attaque','defense','discipline'):
    y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(g).transform('mean'); P={'actuelle':pos(k,YR)}; r=pd.Series(np.nan,D.index); a_=r.copy()
    for s in YR:
        for d in(0,1): tr=ok&(D.season<s)&(D.isD==d); te=(D.season==s)&(D.isD==d); r[te]=mk().fit(XT[tr],yc[tr],ridgecv__sample_weight=w[tr]/w[tr].mean()).predict(XT[te])
        tr=ok&(D.season<s); te=D.season==s; m=lgb.LGBMRegressor(n_estimators=250,learning_rate=.03,num_leaves=8,min_child_samples=80,subsample=.7,subsample_freq=1,colsample_bytree=.4,reg_lambda=20,verbose=-1,n_jobs=2,random_state=1).fit(XT[tr],yc[tr]/yc[tr].std(),sample_weight=w[tr]/w[tr].mean()); a_[te]=m.predict(XT[te])
    P['toutes les stats']=r; P['arbres']=a_; P['melange 3']=rk(P['actuelle'])+rk(r)+rk(a_); z=ok&D.season.isin(YR); q={n:cw(v[z].astype(float),y[z],w[z],D.isD[z]) for n,v in P.items()}; ids,inv=np.unique(D.pid[z],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; B=[np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(150)]
    print(f"{k:11s} "+' | '.join(f'{n} {co(v):.3f}'+('' if n=='actuelle' else (lambda e:f' [{np.percentile(e,2.5):+.3f};{np.percentile(e,97.5):+.3f}]')([co(v,i)-co(q["actuelle"],i) for i in B])) for n,v in q.items()),flush=True)