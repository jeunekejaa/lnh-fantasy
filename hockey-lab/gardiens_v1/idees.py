"""Gardiens, nouvelles idees sur 2014-2019 seulement : zones separees, forme recente, biais de l'equipe (l'autre gardien), biais de l'arena."""
import sys,pathlib; ICI=pathlib.Path(__file__).resolve().parent; __file__=str(ICI/'match.py'); src=(ICI/'match.py').read_text(encoding='utf-8').split("G['part']=part()")[0]; sys.argv=['x','dev']; exec(src); m=G.season.isin(range(2014,2020)).values; r,v=G.r.values,G.v.values; an=(G.date-G.date.min()).dt.days.values; tot=G.n[m].sum(); sc=lambda t:1e4*(t*r-.5*t*t*v)[m].sum()/tot
def et(cle,hl,rr=None,vv=None,autre=None):
    rr=r if rr is None else rr; vv=v if vv is None else vv; S={}; a=np.zeros(len(G)); b=np.zeros(len(G)); k=np.log(2)/hl
    for i,g in enumerate(cle):
        s=S.get(g)
        if s: f=np.exp(-k*(an[i]-s[2])); a[i]=s[0]*f; b[i]=s[1]*f
        S[g]=(a[i]+rr[i],b[i]+vv[i],an[i])
    return a,b
gl=G.goalie.values; a,b=et(gl,250); base=a/(b+200); print('base',round(sc(base),3))
for h in(15,30,60): a2,b2=et(gl,h); print('forme',h,'jours',[(K,round(max(sc(base+q*(a2/(b2+K)-base)) for q in(.1,.2,.4)),3)) for K in(50,100,200)])
at,bt=et(G.opp.values,250); ag,bg=et(list(zip(G.goalie,G.opp)),250); ao,bo=at-ag,bt-bg       # memes equipe, autres gardiens
print("biais d'equipe (autres gardiens)",[(K,q,round(sc(base+q*ao/(bo+K)),3)) for K in(100,300) for q in(.25,.5,1.)])
hm=pd.concat([pd.read_parquet(MV/f'matchs_{y}.parquet',columns=['game','H']) for y in range(2012,2027)]).drop_duplicates('game').set_index('game').H; ar=G.game.map(hm).values; aa,ba=et(ar,500); print("biais d'arena",[(K,q,round(sc(base+q*aa/(ba+K)),3)) for K in(200,600) for q in(.25,.5,1.)])
X['z']=np.digitize(X.x,[.04,.12]); th=0
for z in range(3):
    q=X[X.z==z].groupby(['game','goalie'])[['r','v']].sum().reindex(pd.MultiIndex.from_frame(G[['game','goalie']])).fillna(0); G[f'r{z}'],G[f'v{z}']=q.r.values,q.v.values
s0=0
for w in(0,.3,.6,1.):
    g_=0
    for z in range(3): a3,b3=et(gl,250,G[f'r{z}'].values,G[f'v{z}'].values); t=(1-w)*base+w*(a3+100*base)/(b3+100); g_+=1e4*(t*G[f'r{z}']-.5*t*t*G[f'v{z}'])[m].sum()/tot
    print('zones separees',w,round(g_,3))