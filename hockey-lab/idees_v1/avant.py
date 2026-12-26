"""Talent montre AVANT la LNH : repechage, taille, production junior/AHL/Europe convertie en equivalent LNH. Seulement des saisons <= celle du portrait."""
import json,numpy as np,pandas as pd; from paths import *
L,I=[],[]
for f in (OUT/'profils').glob('*.json'):
    o=json.loads(f.read_text(encoding='utf-8')); p=int(f.stem); d=o['draftDetails'] or {}; I.append(dict(pid=p,pick=d.get('overallPick') or 250,an=d.get('year'),n=o['birthDate'],taille=o['heightInCentimeters'],pos=o['position']))
    for s in o['seasonTotals'] or []:
        if s['gameTypeId']==2 and s.get('points') is not None and (s.get('gamesPlayed') or 0)>0: L.append((p,s['season']//10000,s['leagueAbbrev'],s['gamesPlayed'],s['points']))
I=pd.DataFrame(I).set_index('pid'); L=pd.DataFrame(L,columns=['pid','s','lg','gp','pts']); L.lg=L.lg.replace({'H-East':'NCAA','CCHA':'NCAA','WCHA':'NCAA','ECAC':'NCAA','Big Ten':'NCAA','NCHC':'NCAA','Sweden':'SHL','Russia':'KHL','NLA':'NL','Czechia':'Extraliga','Czech':'Extraliga','Finland':'Liiga'}); L=L.groupby(['pid','s','lg'])[['gp','pts']].sum().reset_index(); L['age']=L.s+.7-pd.to_datetime(L.pid.map(I.n)).dt.year-(pd.to_datetime(L.pid.map(I.n)).dt.dayofyear-1)/365
N=L[L.lg=='NHL'].set_index(['pid','s']); X=L[L.lg!='NHL']
# conversion de chaque ligue : points/match LNH l'annee suivante (ou la meme), passages d'avant 2016 seulement (aucune fuite dans les tests 2016+)
t=[]
for k in(0,1): z=X.assign(s2=X.s+k).merge(L[L.lg=='NHL'].rename(columns={'s':'s2','gp':'g2','pts':'p2'})[['pid','s2','g2','p2']],on=['pid','s2']); t.append(z[(z.s2<=2015)&(z.gp>=15)&(z.g2>=10)])
t=pd.concat(t); F=t.groupby('lg').agg(n=('gp','size'),r=('p2',lambda c:(c.sum()/t.loc[c.index,'g2'].sum())/(t.loc[c.index,'pts'].sum()/t.loc[c.index,'gp'].sum()))); F=F[F.n>=15]; print('conversion (points LNH pour 1 point) :',F.sort_values('n',ascending=False).round(2).T.to_dict())
X=X[X.lg.isin(F.index)&(X.gp>=10)].copy(); X['neq']=X.pts/X.gp*X.lg.map(F.r); X['prec']=X.neq*(1+.08*(24-X.age).clip(0,7))      # faire autant de points plus jeune vaut plus
D=pd.read_parquet(V1/'portrait.parquet',columns=['pid','season','car','isD']); R=[]
for y,d in D.groupby('season'):
    z=X[X.s<=y]; g=z.groupby('pid'); a=pd.DataFrame({'eq':(z.neq*z.gp).groupby(z.pid).sum()/g.gp.sum(),'prec':g.prec.max()}); j=z[z.age<19.5]; a['eq18']=j.groupby('pid').prec.max(); R.append(d.join(a,on='pid'))
D=pd.concat(R).join(I[['pick','taille']],on='pid'); D['lpick']=-np.log(D.pick+5); w=np.exp(-D.car/150); out=D[['pid','season']].copy()
for c in('eq','prec','eq18','lpick','taille'):                                # compare aux joueurs de meme position ; compte surtout quand le passe LNH est court
    m=D.groupby(['season','isD'])[c].transform('mean'); s=D.groupby('isD')[c].transform('std'); v=((D[c]-m)/s).clip(-3,3).fillna(0); out['n0_'+c]=v; out['n0_w_'+c]=v*w
print('profils',len(I),'| couverture portrait',round(D.pid.isin(I.index).mean(),3),'| prod. junior connue',round(D.eq18.notna().mean(),3)); out.to_parquet(OUT/('avant.parquet' if D.pid.isin(I.index).mean()>.97 else 'avant_partiel.parquet'))
