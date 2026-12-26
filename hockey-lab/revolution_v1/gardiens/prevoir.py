"""Les mesures connues AVANT le match ameliorent-elles gardiens_v1/match.py ? 2014-2019. Coefficient appris seulement sur les saisons d'avant. Gain par 10 000 tirs, intervalle par gardien."""
from mesure import *
sys.path.insert(0,str(R0/'talent_v1')); from paths import XG,MV
X=pd.read_parquet(XGF,columns=['season','game','goalie','opp','goal','ev','xg_tal','en','sk_for','sk_ag','reb']); X=X[(X.season<2020)&(X.en==0)&(X.goalie>0)]; l=X.groupby('season')[['goal','xg_tal']].sum(); X['x']=(X.xg_tal*X.season.map(l.goal/l.xg_tal)).clip(.001,.97); X['r']=X.x-X.goal; X['v']=X.x*(1-X.x)
on=X.ev!='missed-shot'; cl=np.digitize(X.x,[.02,.05,.10,.18]); k=X.groupby(['season',cl,on]).agg(g=('goal','mean'),q=('x','mean')); X['xo']=np.where(on,pd.Series(list(zip(X.season,cl,on)),index=X.index).map((k.g/k.q).to_dict())*X.x,0); X['ro']=X.xo-X.goal*on; X['vo']=X.xo*(1-X.xo)
W={'cadre':(X.ro,X.vo)}
for p in(-.5,.5,1.): W[f'xg^{p}']=(X.r*X.x**p,X.v*X.x**p)
W['egalite num.']=(X.r*(X.sk_for==X.sk_ag),X.v*(X.sk_for==X.sk_ag)); W['danger>5%']=(X.r*(X.x>.05),X.v*(X.x>.05)); W['danger<5%']=(X.r*(X.x<=.05),X.v*(X.x<=.05)); W['sans rebonds']=(X.r*(X.reb==0),X.v*(X.reb==0))
for i,(a,b) in enumerate(W.values()): X[f'a{i}'],X[f'b{i}']=a.astype(float),b.astype(float)
M=pd.concat([pd.read_parquet(MV/f'matchs_{y}.parquet',columns=['game','date','H']) for y in range(2010,2020) if (MV/f'matchs_{y}.parquet').exists()]).drop_duplicates('game')
G=X.groupby(['game','goalie','opp','season'])[['r','v']+[f'{c}{i}' for i in range(len(W)) for c in'ab']].sum(); G['n']=X.groupby(['game','goalie','opp','season']).size(); G=G.reset_index().merge(M,on='game'); G['date']=pd.to_datetime(G.date)
print('champ opp = equipe du gardien ?',end=' '); g0=lire(range(2010,2020)); feats=['gel','reb_libre','rate','xg15','g_perte','sortie','dist5','xga','tent','pour']
G=G.merge(g0[['game','goalie','team','home','toi']+[c+f for f in feats for c in('r_','n_')]],on=['game','goalie'],how='left').fillna(0); print((G.opp==G.team).mean().round(3)); G=G.sort_values(['date','game']).reset_index(drop=True); an=(G.date-G.date.min()).dt.days.values; gl=G.goalie.values; r,v=G.r.values,G.v.values
def et(cle,hl,rr,vv):
    S={}; a=np.zeros(len(G)); b=np.zeros(len(G)); k=np.log(2)/hl
    for i,g in enumerate(cle):
        s=S.get(g)
        if s: f=np.exp(-k*(an[i]-s[2])); a[i]=s[0]*f; b[i]=s[1]*f
        S[g]=(a[i]+rr[i],b[i]+vv[i],an[i])
    return a,b
YR=range(2014,2020); m=G.season.isin(YR).values; tot=G.n[m].sum(); gain=lambda t:t*r-.5*t*t*v; rng=np.random.default_rng(5); fg=pd.factorize(G.goalie[m])[0]; ng=fg.max()+1; nn=np.bincount(fg,G.n[m]); IX=rng.integers(0,ng,(2000,ng))
def dire(nm,t,ref):
    e=(gain(t)-gain(ref)); s=np.bincount(fg,e[m]); bo=1e4*s[IX].sum(1)/nn[IX].sum(1); h=G.home.values==1; ho=[1e4*e[m&q].sum()/G.n[m&q].sum() for q in(h,~h)]
    print(f'{nm:30s} {1e4*s.sum()/tot:+.3f} [{np.percentile(bo,2.5):+.3f};{np.percentile(bo,97.5):+.3f}] saisons {sum(e[(G.season==y).values].sum()>0 for y in YR)}/6 | dom {ho[0]:+.2f} etr {ho[1]:+.2f}',flush=True)
a,b=et(gl,250,r,v); base=a/(b+200); dire('base (contre moyen)',base,0*r)
aa,ba=et(np.where(G.home==1,G.team,-1-G.game),500,r,v); H=G.H.values; aa,ba=et(H,500,r,v); ar=aa/(ba+200); dire('biais arena (ajout)',base+ar,base)
def marche(Z,ref):                                                            # coefficients appris sur les saisons precedentes
    Z=np.column_stack(Z); t=ref.copy()
    for y in YR:
        q=(G.season<y).values; A=(Z[q]*v[q,None]).T@Z[q]; c=np.linalg.solve(A+np.eye(Z.shape[1])*1e-9*np.trace(A),Z[q].T@(r[q]-ref[q]*v[q])); w=(G.season==y).values; t[w]=ref[w]+Z[w]@c
    return t,c
print('--- mesures invisibles, une par une'); Z={}
for f in feats:
    n=G['n_'+f].values; a1,b1=et(gl,500,G['r_'+f].values,n); z=a1/(b1+n[n>0].mean()*15); z/=z[m].std(); Z[f]=z; t,c=marche([z],base); dire(f+f' (coef {100*c[0]:+.2f})',t,base)
for nm,L in(('gel+rate+reb_libre+g_perte',['gel','rate','reb_libre','g_perte']),('toutes',feats)): t,c=marche([Z[f] for f in L],base); dire(nm,t,base)
t,c=marche([Z['gel']],base+ar); dire('gel par-dessus arena',t,base+ar)
print('--- quels tirs revelent le talent (remplacent la base ; echelle apprise avant)')
for i,nm in enumerate(W):
    for K in(200,):
        a1,b1=et(gl,250,G[f'a{i}'].values,G[f'b{i}'].values); f=(G[f'b{i}'].sum()/v.sum()); z=a1/(b1+K*f); t,c=marche([z],0*r); t0,_=marche([base],0*r); dire(f'{nm} (echelle {c[0]:.2f})',t,t0)
print('--- usure'); D=pd.Series(an).groupby(gl).diff().fillna(200).values; cs=pd.Series(G.n.values.astype(float)); t7=np.zeros(len(G)); t21=np.zeros(len(G))
for g,ix in pd.Series(np.arange(len(G))).groupby(gl):
    ix=ix.values; q=an[ix]; c_=np.r_[0,np.cumsum(G.n.values[ix])]; pos=np.arange(len(ix)); t7[ix]=c_[pos]-c_[np.searchsorted(q,q-7)]; t21[ix]=c_[pos]-c_[np.searchsorted(q,q-21)]
U={'tirs 7 jours':(t7-t7.mean())/t7.std(),'tirs 21 jours':(t21-t21.mean())/t21.std(),'deux soirs':(D==1)*1.,'inactif 10 a 60 j':((D>=10)&(D<=60))*1.}
for nm,u in U.items():
    res=r-base*v; e=(u*res).sum()/(u*u*v).sum(); u0=u-(u*v).sum()/v.sum(); e=(u0*res).sum()/(u0*u0*v).sum(); se=1/np.sqrt((u0*u0*v).sum())
    P=pd.DataFrame(dict(g=gl,p=G.groupby('goalie').cumcount()%2,a=u0*res,b=u0*u0*v)).groupby(['g','p'])[['a','b']].sum().unstack(); ok=(P.b.min(axis=1)>P.b.sum(axis=1).median()/2); s0,s1=P.a[0]/P.b[0],P.a[1]/P.b[1]; co=np.corrcoef(s0[ok],s1[ok])[0,1]
    a1,b1=et(gl,1500,u0*res,u0*u0*v); t,c=marche([u0],base); print(f'{nm}: effet moyen {100*e:+.2f} % [{100*(e-1.96*se):+.2f};{100*(e+1.96*se):+.2f}] | propre au gardien, pairs/impairs {co:+.2f} (n{ok.sum()})'); dire('  moyen',t,base); dire('  propre au gardien',base+u0*a1/(b1+200),base)
