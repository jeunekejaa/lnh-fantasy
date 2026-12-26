"""DEFENSE v2 pour les cartes (accord d'Ulysse, 26 dec. 2026). Meme melange que final.py, aucun reglage nouveau. Lancer avant valeur_v1/note.py et fiches_v1/fiche.py.
-> lab/revolution_v1/synthese/defense_v2.parquet : pid season isD score jd60 (chances accordees en moins par 60 min, echelle calee sur 2017-2019)
-> lab/revolution_v1/synthese/defense_v2.json : note, rang, familles et mesures expliquees, saison 2026-27
Part d'une famille = ampleur moyenne du changement de la note quand on remplace ses mesures par celles d'un joueur moyen."""
import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent)); from banc import *; from banc import _col; from textes import echelle; import lightgbm as lgb
t=pd.read_parquet(R0/'lab/revolution_v1/synthese/table.parquet'); NV=['t_def','t_off','iso_sortie','iso_terr','iso_retient','h_etat_laisse_centre','h_herit_net10']+[c for c in t if c.startswith('f_fut_g')]+['c_etouffe_tirs','c_etouffe_xg','c_etouffe_qual','c_etouffe_vedettes','c_mult_tirs','c_mult_xg','c_mult_qual']
O2=R0/'lab/revolution_v1/synthese'; S0=2026; YR=range(2017,2027); X2=pd.concat([XT]+[_col(t[c]).rename('n_'+c) for c in NV],axis=1); CH=json.loads((R0/'situations_v1/choix_familles.json').read_text()); y,w,mn,_=T['defense']; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(g).transform('mean')
OLD=list(CASES['defense']); CASES['defense']=OLD+[a for a,_ in CH['defense']]; [SENS['defense'].__setitem__(a,b) for a,b in CH['defense']]; AN=CASES['defense']; fa=pos('defense',YR); r=pd.Series(np.nan,D.index); a_=r.copy(); MD={}
for s in YR:
    for d in(0,1): u=ok&(D.season<s)&(D.isD==d); v=(D.season==s)&(D.isD==d); m=mk().fit(X2[u],yc[u],ridgecv__sample_weight=w[u]/w[u].mean()); r[v]=m.predict(X2[v]); MD[d]=m
    u=ok&(D.season<s); v=D.season==s; m=lgb.LGBMRegressor(n_estimators=250,learning_rate=.03,num_leaves=8,min_child_samples=80,subsample=.7,subsample_freq=1,colsample_bytree=.4,reg_lambda=20,verbose=-1,n_jobs=4,random_state=1).fit(X2[u],yc[u]/yc[u].std(),sample_weight=w[u]/w[u].mean()); a_[v]=m.predict(X2[v]); MD['a']=m
P=[fa,r,a_]; ms=[(p.groupby(g).transform('mean'),p.groupby(g).transform('std')) for p in P]; comb=lambda Q:-sum((q-m)/s for q,(m,s) in zip(Q,ms))/3; sc=comb(P); jd=pd.Series(np.nan,D.index)
for d in(0,1): k=ok&(D.isD==d)&D.season.isin(range(2017,2020)); x=sc[k]-sc[k].groupby(D.season).transform('mean'); z=yc[k]-yc[k].groupby(D.season).transform('mean'); b=(w[k]*x*-z).sum()/(w[k]*x*x).sum(); print('pente','def.' if d else 'att.',round(b,4)); jd[D.isD==d]=b*sc[D.isD==d]
pd.DataFrame(dict(pid=D.pid,season=D.season,isD=D.isD,score=sc,jd60=jd)).dropna().to_parquet(O2/'defense_v2.parquet')
n_=lambda L:['n_'+c for c in L]; FM={'etouffe':n_(['t_def']+[c for c in NV if c.startswith('c_etouffe')]),'rondelle':n_(['iso_sortie','iso_terr','iso_retient']),'gestes':n_([c for c in NV if c.startswith('f_')]),'fins':n_([c for c in NV if c.startswith('h_')]),'autres':n_(['t_off']+[c for c in NV if c.startswith('c_mult')]),'ancienne':list(AN)}; FM['reste']=[c for c in X2 if c not in sum(FM.values(),[]) and c!='isD']
te=D.season==S0; jeu=te&(D.gp>=20); ct={}; F_s=F.copy()
for f,L in FM.items():
    Z=X2[te].copy(); L=[c for c in L if c in Z]; Z[L]=Z[L].groupby(D.isD[te]).transform('mean')
    z=[c for c in L if c in AN]; 
    if z: F.loc[te,z]=0.; q0=pos('defense',[S0])[te]; F.loc[te,z]=F_s.loc[te,z]
    else: q0=fa[te]
    q1=pd.Series(np.nan,Z.index)
    for d in(0,1): v=D.isD[te]==d; q1[v]=MD[d].predict(Z[v])
    q2=pd.Series(MD['a'].predict(Z),Z.index); ct[f]=sc[te]-comb([q0.reindex(D.index),q1.reindex(D.index),q2.reindex(D.index)])[te]
ct=pd.DataFrame(ct)[jeu[te]]; mp=ct.sub(ct.groupby(D.isD).transform('mean')); im=mp.abs().groupby(D.isD).mean(); part=im.div(im.sum(axis=1),axis=0)*100; print(part.round(0).to_string())
st=[np.load(R0/f'lab/revolution_v1/rondelle/st_{y_}.npz')['Y'] for y_ in(2024,2025,2026)]; tx_=sum(z[:,3].sum()+z[:,4].sum() for z in st)/sum(z[:,2].sum()+z[:,0].sum() for z in st); print('sorties par seconde en zone',round(float(tx_),4))
br=lambda c:pd.Series(t[c].reindex(key).values,D.index); GG=[c for c in NV if c.startswith('f_')]; ME=dict(etouffe=100*br('c_etouffe_tirs'),tdef=br('t_def')*3600,sortie=100*br('iso_sortie')/tx_,terr=100*br('iso_terr'),aide=100*br('c_mult_tirs')); ME=pd.DataFrame(ME)[jeu]; ME=ME-ME.groupby(D.isD).transform('mean'); gd=D.isD[jeu]; NM=ME.apply(lambda c:echelle(c,gd)); nt_=echelle(sc[jeu],gd); rg=sc[jeu].groupby(gd).rank(ascending=False,method='min').astype(int); n=gd.groupby(gd).transform('size'); an=echelle(-fa[jeu],gd)
def pts(i,f): d=gd[i]; s=sc[jeu][gd==d]; m=s.mean(); e=lambda x:50+50*(x-m)/((s.max()-m) if x>=m else (m-s.min())); return round(float(e(sc[i])-e(sc[i]-mp.loc[i,f])),1)
J={'part':{str(d):{f:round(float(part.loc[d,f]),1) for f in FM} for d in(0,1)},'joueurs':{str(int(D.pid[i])):dict(note=float(nt_[i]),rang=int(rg[i]),n=int(n[i]),effet={f:pts(i,f) for f in FM},mes={c:[round(float(ME.loc[i,c]),2),float(NM.loc[i,c])] for c in ME}) for i in ME.index}}
(O2/'defense_v2.json').write_text(json.dumps(J),encoding='utf-8'); print(len(J['joueurs']))
nm=pd.read_csv(R0/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid').joueur
for p in(8476958,8480069,8481540,8478402,8477934): print(nm.get(p),J['joueurs'].get(str(p)))
print(ME.describe().round(2).loc[['mean','std','min','max']].to_string())
q=pd.read_csv(R0/'donnees_xg/cases_2026-27.csv',encoding='utf-8-sig'); q['defense']=[round(J['joueurs'][str(p)]['note'],1) if str(p) in J['joueurs'] else a for p,a in zip(q.pid,q.defense)]; q['defense_rang']=[round(100*(J['joueurs'][str(p)]['n']-J['joueurs'][str(p)]['rang']+1)/J['joueurs'][str(p)]['n'],1) if str(p) in J['joueurs'] else a for p,a in zip(q.pid,q.defense_rang)]; q.to_csv(R0/'donnees_xg/cases_2026-27.csv',index=False,encoding='utf-8-sig'); print('cases :',list(q.columns))
