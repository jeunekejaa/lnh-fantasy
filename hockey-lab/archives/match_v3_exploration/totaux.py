"""Marche des totaux (plus/moins) : regression sur les SOMMES des deux equipes, entrainee sur le passe ; EXPLORATOIRE (aucun prix de total dans nos cotes : seuil de rentabilite suppose 52,4 % a -110)."""
from dev import *; import json,glob; from paths import ROOT; from scipy.stats import poisson
F=pd.read_parquet(OUT/'traits.parquet'); F=F[F.season>=2013].reset_index(drop=True); c=[k[2:] for k in F if k.startswith('h_') and k[2:] not in('tz','route')]; X=pd.DataFrame({k:F['h_'+k]+F['v_'+k] for k in c}); g=pd.concat([pd.read_parquet(OUT/f'matchs_{y}.parquet') for y in range(2013,2027)]).set_index('game'); tot=(g.hs+g.as_)[F.game].values
L=pd.concat([F[['game','season','date']],X],axis=1); L['tot']=tot; o=[]
for f in glob.glob(str(ROOT/'donnees/odds/2*.json')):
    for x in json.load(open(f)):
        q=x.get('closing_line') or {}
        if q.get('total'): o.append((int(x['id']),q['total'],x['homeScore']+x['awayScore']))
L=L.merge(pd.DataFrame(o,columns=['game','ligne','t2']).drop_duplicates('game'),on='game',how='left'); print('accord totaux',(L.tot==L.t2)[L.ligne.notna()].mean())
# niveau de la ligue : moyenne des 400 derniers matchs avant la soiree
L=L.sort_values(['date','game']).reset_index(drop=True); d=L.groupby('date').tot.agg(['sum','size']); cs,cn=d['sum'].cumsum().shift(),d['size'].cumsum().shift(); m=(cs-cs.shift(45).fillna(0))/(cn-cn.shift(45).fillna(0)); L['niv']=L.date.map(m).fillna(5.6)
for s in range(2020,2027):
    a,b=L[L.season<s],L.season==s; k=c+['niv']; w=.8**(s-a.season); q=make_pipeline(StandardScaler(),Ridge(alpha=6000)).fit(a[k],a.tot-a.niv,ridge__sample_weight=w); L.loc[b,'p']=q.predict(L.loc[b,k])+L.loc[b,'niv']
z=L[(L.season>=2020)&L.ligne.notna()].copy(); print('matchs',len(z),'| erreur moyenne : nous',(z.p-z.tot).abs().mean().round(4),'ligne',(z.ligne-z.tot).abs().mean().round(4),'| RMSE nous',((z.p-z.tot)**2).mean()**.5,'ligne',((z.ligne-z.tot)**2).mean()**.5,'biais nous/ligne',(z.p-z.tot).mean().round(3),(z.ligne-z.tot).mean().round(3))
z['po']=1-poisson.cdf(np.floor(z.ligne),z.p); z['pu']=poisson.cdf(np.ceil(z.ligne)-1,z.p); z['e']=z.po/(z.po+z.pu)-.5; n=z[z.tot!=z.ligne]
for e in(0,.03,.05,.08): k=n[n.e.abs()>e]; h=((k.tot>k.ligne)==(k.e>0)); print(f'ecart >{e:.0%} : {len(k)} choix, reussite {h.mean():.3f} ±{1.96*(h.std()/len(k)**.5):.3f} | plus {h[k.e>0].mean():.3f} ({(k.e>0).sum()}) moins {h[k.e<0].mean():.3f} ({(k.e<0).sum()})')
print('par saison (ecart >3 %)',{s:round(float((((q:=n[(n.season==s)&(n.e.abs()>.03)]).tot>q.ligne)==(q.e>0)).mean()),3) for s in range(2020,2027)})
