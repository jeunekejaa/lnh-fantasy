"""Que vaut un gel ? Apres un arret a 5 contre 5 : buts et buts attendus, pour et contre, dans les 10, 30 et 60 s, que le jeu ait ete arrete ou non. 2012-2019.
(1) arret gele contre arret joue, situations identiques. (2) par gardien : ceux qui gelaient plus la saison d'AVANT voient-ils moins de danger ensuite ?"""
from mesure import *
X=pd.read_parquet(XGF,columns=['season','game','t','team','shooter','goal','en','xg_cal']); P=[]
for y in range(2012,2020):
    d=pd.read_parquet(EV/f'ev_{y}.parquet').reset_index(drop=True); g,t,ty=d.game.values,d.t.values,d.typ.values.astype(str); n=np.minimum(np.arange(len(d))+1,len(d)-1); fz=(ty[n]=='stoppage')&(g[n]==g)&(t[n]-t<=2)&np.isin(d.reason.values[n].astype(str),['goalie-stopped-after-sog','puck-frozen'])
    w=np.where((ty=='shot-on-goal')&(d.goalie.values>0)&(d.sit=='1551').values)[0]; H=d.H.values[w]; own=d.own.values[w]; sx=np.where(own==H,d.x.values[w],-d.x.values[w]); yy=d.y.values[w]; dist=np.nan_to_num(np.hypot(89-sx,yy),nan=35)
    s=pd.DataFrame(dict(season=y,game=g[w],t=t[w],own=own,goalie=d.goalie.values[w],team=np.where(own==H,d.A.values[w],H),gel=fz[w]*1.,kd=np.digitize(dist,[8,12,17,23,30,37,45,55,66]),ka=np.digitize(np.nan_to_num(np.abs(np.degrees(np.arctan2(yy,89-sx)))),[15,35,55]),sc=np.clip(np.where(own==H,d.hs-0*d.as_,d.as_).astype(int)[w] if False else np.where(own==H,(d.hs-d.as_).values[w],(d.as_-d.hs).values[w]),-2,2)))
    x=X[(X.season==y)&(X.en==0)].sort_values(['game','t']); key=x.game.values*10000+x.t.values
    for nm,cond in(('c',True),('p',False)):
        # cumul par equipe : cle match*equipe
        for sfx,col in(('x','xg_cal'),('b','goal')):
            kk=(x.game.values%1000000)*100000000+x.team.values*10000+x.t.values; o=np.argsort(kk,kind='stable'); ks=kk[o]; cu=np.r_[0,np.cumsum(x[col].values[o])]; te=s.own.values if cond else s.team.values; q=(s.game.values%1000000)*100000000+te*10000+s.t.values
            for h in(10,30,60): s[f'{nm}{sfx}{h}']=cu[np.searchsorted(ks,q+h,'right')]-cu[np.searchsorted(ks,q,'right')]
    P.append(s)
s=pd.concat(P,ignore_index=True); cles=['season','kd','ka','sc']; V=[f'{a}{b}{h}' for h in(10,30,60) for a in'cp' for b in'xb']; C=s.groupby(cles)[V+['gel']].transform('mean'); R=s[V+['gel']]-C; rng=np.random.default_rng(3); gm=pd.factorize(s.game)[0]; NG=gm.max()+1
print(len(s),'arrets ; geles',round(s.gel.mean(),3)); print('(1) par 1000 arrets, gele moins joue (contre = subi, pour = cree)')
def boot(num,den,grp,n):
    a,b=np.bincount(grp,num),np.bincount(grp,den); I=rng.integers(0,n,(500,n)); q=a[I].sum(1)/b[I].sum(1); return a.sum()/b.sum(),np.percentile(q,2.5),np.percentile(q,97.5)
for h in(10,30,60):
    for b in'xb':
        L=[]
        for y in(R[f'c{b}{h}'],R[f'p{b}{h}'],R[f'c{b}{h}']-R[f'p{b}{h}']): L.append('%+.2f [%+.2f;%+.2f]'%tuple(1000*q for q in boot((R.gel*y).values,(R.gel**2).values,gm,NG)))
        print(h,'s','xG' if b=='x' else 'buts','contre',L[0],'| pour',L[1],'| net',L[2])
print('(2) par gardien : pente sur le taux de gel de la saison precedente, par 1000 arrets pour +100 % de gel ; equipe-saison retiree')
F=lire(range(2010,2020)).groupby(['goalie','season'])[['r_gel','n_gel']].sum(); F['z']=F.r_gel/(F.n_gel+300); F=F[F.n_gel>200].z.reset_index(); F['season']+=1; s['z']=s[['goalie','season']].merge(F,on=['goalie','season'],how='left').z.values; q=s.z.notna().values; r=R[q].copy(); ts=s[q].groupby(['team','season']); r['z']=s.z[q]-ts.z.transform('mean'); gg=pd.factorize(s.goalie[q])[0]
for nm in('gel','cx30','px30','cx60','px60','cb60','pb60'):
    y=r[nm]-r[nm].groupby([s.team[q],s.season[q]]).transform('mean'); print(nm,'%+.4f [%+.4f;%+.4f]'%boot((r.z*y).values,(r.z**2).values,gg,gg.max()+1))
y=r.cx60-r.px60; y=y-y.groupby([s.team[q],s.season[q]]).transform('mean'); print('net xG 60 s','%+.4f [%+.4f;%+.4f]'%boot((r.z*y).values,(r.z**2).values,gg,gg.max()+1))
# qui gele : situation
print('gel selon pointage du tireur (-2..2)',s.groupby('sc').gel.mean().round(3).to_dict())
S=lire(range(2010,2020)).groupby(['goalie','season'])[['r_gel','n_gel','r_g_perte','n_g_perte']].sum(); S=S[S.n_gel>=700]; pd.set_option('display.width',200); z=(S.r_gel/S.n_gel)
import glob,json
N={}
for f in glob.glob(str(R0/'donnees'/'nhl_stats'/'*.json')):
    if 'goalie' in f.lower():
        try: j=json.load(open(f,encoding='utf-8'))
        except Exception: continue
        for e in(j if isinstance(j,list) else j.get('data',[])):
            if isinstance(e,dict) and 'playerId' in e: N[e['playerId']]=e.get('goalieFullName','?')
u=z.xs(2019,level='season').sort_values(); print('noms connus',len(N)); print('bas 2019',[(N.get(i,i),round(100*x,1)) for i,x in u.head(5).items()]); print('haut 2019',[(N.get(i,i),round(100*x,1)) for i,x in u.tail(5)[::-1].items()])
