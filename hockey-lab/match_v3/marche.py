"""Comparaison unique au marche (cotes de fermeture)."""
from dev import *; import json,glob; from paths import ROOT
S2=SETS['tout']; E2=[c.replace('r_','e_') if c.startswith('r_') else c for c in S2]; T=list(range(2020,2027))
for n,c in(('soir',S2),('matin',E2)):
    for s in T: k=D.season==s; D.loc[k,n]=fp(D[D.season<s],D[k],c,'log',.003)
od=[]
for f in glob.glob(str(ROOT/'donnees/odds/2*.json')):
    for x in json.load(open(f)):
        c=x.get('closing_line') or {}
        if c.get('home_ml') is not None and c.get('away_ml') is not None: od.append((int(x['id']),c['home_ml'],c['away_ml'],int(x['homeScore']>x['awayScore'])))
O=pd.DataFrame(od,columns=['game','hm','am','w2']).drop_duplicates('game'); ip=lambda m:np.where(m>0,100/(m+100.),-m/(-m+100.)); O['ph']=ip(O.hm); O['pa']=ip(O.am); O['mkt']=O.ph/(O.ph+O.pa)
x=D[D.season>=2020].merge(O,on='game'); print('matchs',len(x),'accord resultat',(x.w2==x.win).mean().round(5),'marge des books',round((x.ph+x.pa-1).mean(),4)); lo=lambda p:np.log(p/(1-p)); x['lm'],x['ls'],x['lt']=lo(x.mkt),lo(x.soir),lo(x.matin)
for s in range(2021,2027):
    a,b=x[x.season<s],x.season==s
    for n,c in(('mkt recal',['lm']),('mkt+soir',['lm','ls']),('mkt+matin',['lm','lt'])): m=LogisticRegression(C=100).fit(a[c],a.win); x.loc[b,n]=m.predict_proba(x.loc[b,c])[:,1]
    if s==2026: print('poids appris marche/V3',m.coef_.round(2) if 0 else LogisticRegression(C=100).fit(a[['lm','ls']],a.win).coef_.round(2))
rng=np.random.default_rng(1)
def comp(z,n,ref):
    y=z.win.values; d=br(z[n],y)-br(z[ref],y); u,i=np.unique(z.date.values,return_inverse=True); S,N=np.bincount(i,d),np.bincount(i); b=[S[k].sum()/N[k].sum() for k in(rng.integers(0,len(N),len(N)) for _ in range(3000))]; l,h=np.percentile(b,[2.5,97.5]); return f'{d.mean():+.5f} [{l:+.5f};{h:+.5f}] P(meilleur)={np.mean(np.array(b)<0):.2f}'
def tab(z,names,ref,t):
    y=z.win.values; print(f'\n== {t} : {len(z)} matchs (reference {ref})')
    for n in names: p=z[n].values; print(f'  {n:10s} Brier {br(p,y).mean():.5f} ll {-np.log(np.where(y==1,p,1-p)).mean():.5f} gagnants {((p>.5)==y).mean():.3f} | {comp(z,n,ref)}')
tab(x,['mkt','soir','matin'],'mkt','V3 contre marche, 2020-2026'); z=x[x.season>=2021]; tab(z,['mkt','mkt recal','soir','mkt+soir','mkt+matin'],'mkt recal','Information ajoutee, 2021-2026')
for s in T: q=x[x.season==s]; y=q.win.values; print(s,len(q),'marche',br(q.mkt,y).mean().round(4),'V3 soir',br(q.soir,y).mean().round(4),'V3 matin',br(q.matin,y).mean().round(4), 'melange',br(q['mkt+soir'],y).mean().round(4) if s>2020 else '')
print('\nMises simulees a la cote de fermeture (1 unite), probabilite = melange')
for n in('mkt+soir','soir'):
    for e in(0,.02,.04): 
        dh=ip(z.hm); eh=z[n]/dh-1; ea=(1-z[n])/ip(z.am)-1; h=eh>=ea; ed=np.where(h,eh,ea); pay=np.where(h,np.where(z.win==1,1/dh-1,-1),np.where(z.win==0,1/ip(z.am)-1,-1)); k=ed>e; print(f'  {n:9s} avantage>{e:.0%}: {k.sum()} mises rendement {pay[k].mean():+.3f} ±{1.96*pay[k].std()/k.sum()**.5:.3f}')
x.to_parquet(OUT/'pred_marche.parquet')
