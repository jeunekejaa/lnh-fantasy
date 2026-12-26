"""Melange final. final.py dev | conf (CONF=responsable exige).
actuelle = equation des cartes ; condense = equation+familles, ridge toutes stats, arbres (deja teste) ; revolution = memes trois recettes, mais ridge et arbres voient aussi les nouvelles mesures. Parts egales, aucun poids regle."""
import sys,pathlib,os; Q0=sys.argv[1]; H=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(H)); from banc import *; from banc import _col; import lightgbm as lgb
if Q0=='conf' and os.environ.get('CONF')!='responsable': raise SystemExit('verrouille')
t=pd.read_parquet(R0/'lab/revolution_v1/synthese/table.parquet'); NV=['t_def','t_off','iso_sortie','iso_terr','iso_retient','h_etat_laisse_centre','h_herit_net10']+[c for c in t if c.startswith('f_fut_g')]+['c_etouffe_tirs','c_etouffe_xg','c_etouffe_qual','c_etouffe_vedettes','c_mult_tirs','c_mult_xg','c_mult_qual']
YR=range(2016,2020) if Q0=='dev' else range(2020,2026); X2=pd.concat([XT]+[_col(t[c]).rename('n_'+c) for c in NV],axis=1); CH=json.loads((R0/'situations_v1/choix_familles.json').read_text()); rk=lambda s:s.groupby(g).transform(lambda q:(q-q.mean())/q.std()); rng=np.random.default_rng(6); W_={k:list(v) for k,v in CASES.items()}
for k in (('defense','attaque','net') if Q0=='conf' else ('defense','attaque','chances','passes','discipline','finition','avantage','net')):
    y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(g).transform('mean'); P={}
    if k!='net': P['actuelle']=pos(k,YR); CASES[k]=W_[k]+[a for a,_ in CH[k]]; [SENS[k].__setitem__(a,s) for a,s in CH[k]]; fa=pos(k,YR); CASES[k]=W_[k]
    R_={}
    for nm,Z in(('v',XT),('n',X2)):
        r=pd.Series(np.nan,D.index); a_=r.copy()
        for s in YR:
            for d in(0,1): tr=ok&(D.season<s)&(D.isD==d); te=(D.season==s)&(D.isD==d); r[te]=mk().fit(Z[tr],yc[tr],ridgecv__sample_weight=w[tr]/w[tr].mean()).predict(Z[te])
            tr=ok&(D.season<s); te=D.season==s; a_[te]=lgb.LGBMRegressor(n_estimators=250,learning_rate=.03,num_leaves=8,min_child_samples=80,subsample=.7,subsample_freq=1,colsample_bytree=.4,reg_lambda=20,verbose=-1,n_jobs=3,random_state=1).fit(Z[tr],yc[tr]/yc[tr].std(),sample_weight=w[tr]/w[tr].mean()).predict(Z[te])
        R_[nm]=(r,a_)
    b=rk(fa) if k!='net' else 0; P['condense']=b+rk(R_['v'][0])+rk(R_['v'][1]); P['ridge+']=R_['n'][0]; P['revolution']=b+rk(R_['n'][0])+rk(R_['n'][1])
    z=ok&D.season.isin(YR); q={n:cw(v[z].astype(float),y[z],w[z],D.isD[z]) for n,v in P.items()}; ids,inv=np.unique(D.pid[z],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; B_=[np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(200)]; ic=lambda a,c:(lambda e:f'[{np.percentile(e,2.5):+.3f};{np.percentile(e,97.5):+.3f}]')([co(q[a],i)-co(q[c],i) for i in B_])
    st=sum(co(q['revolution'],(q['revolution'].s==s).values)>co(q['condense'],(q['condense'].s==s).values) for s in YR); pd_=' '.join(f"{'att' if d==0 else 'def'} {co(q['condense'],(q['condense'].d==d).values):.3f}->{co(q['revolution'],(q['revolution'].d==d).values):.3f}" for d in(0,1))
    print(f"{Q0} {k:10s} "+' '.join(f'{n} {co(v):.3f}' for n,v in q.items())+f" | rev-condense {ic('revolution','condense')} {st}/{len(YR)}"+(f" rev-actuelle {ic('revolution','actuelle')}" if k!='net' else '')+' | '+pd_,flush=True)
    mv=(D.team[z]!=D.n_team[z]).values&D.n_team[z].notna().values; L=np.flatnonzero(mv); im=[rng.choice(L,len(L)) for _ in range(300)]; a0='actuelle' if k!='net' else 'condense'; e=[co(q['revolution'],i)-co(q[a0],i) for i in im]
    print(f"   changent d'equipe n={mv.sum()} "+' '.join(f'{n} {co(v,mv):.3f}' for n,v in q.items())+f" | revolution-{a0} [{np.percentile(e,2.5):+.3f};{np.percentile(e,97.5):+.3f}]",'| par saison (revolution-'+a0+')',[round(co(q['revolution'],(q['revolution'].s==s).values)-co(q[a0],(q[a0].s==s).values),3) for s in YR],flush=True)
