"""Trajectoire + cibles moins bruitees, contre le modele actuel. prog.py dev|conf h [variantes]"""
from commun import *; MODE,H=sys.argv[1],int(sys.argv[2]); VAR=sys.argv[3:]
YR={('dev',1):range(2017,2020),('dev',3):range(2017,2020),('conf',1):range(2020,2026),('conf',3):range(2020,2024)}[MODE,H]
A=pd.read_parquet(OUT/'moities.parquet'); C=['d','db','dx','Tdur','tb','tx','toi','toi_ev','pt','ix','un']
def taux(g,k=20000):                                                          # retrecis vers 0 quand il y a peu de temps
    o=(g.Tdur-g.d).clip(lower=600); d=g.d.clip(lower=60); r=g.d/(g.d+k); return pd.DataFrame({'x':((g.dx/d)-(g.tx-g.dx)/o)*3600*r,'b':((g.db/d)-(g.tb-g.db)/o)*3600*r,'t':g.toi_ev/g.un/60,'p':g.pt*3600/(g.toi+15000),'i':g.ix*3600/(g.toi+15000)})
an=A.groupby(['pid','season'])[C].sum(); TA=taux(an); m0,m1=[A[A.h==h].set_index(['pid','season'])[C] for h in(0,1)]; TM=(taux(m1)-taux(m0))
key=lambda k:pd.MultiIndex.from_arrays([D.pid,D.season-k]); PROG=[]
for c in 'xbtpi':
    a,b,e=[TA[c].reindex(key(k)).values for k in(0,1,2)]; D['g_'+c+'0']=a; D['g_'+c+'1']=a-b; D['g_'+c+'2']=b-e; D['g_'+c+'m']=TM[c].reindex(key(0)).values; PROG+=[f'g_{c}{q}' for q in '012m']
D['g_x1j']=D.g_x1*(D.age<24); D['g_t1j']=D.g_t1*(D.age<24); PROG+=['g_x1j','g_t1j']; D[PROG]=D[PROG].replace([np.inf,-np.inf],np.nan).fillna(0)
q=an.copy(); o=(q.Tdur-q.d).clip(lower=600); D['xrel']=(((q.dx/q.d.clip(lower=60))-(q.tx-q.dx)/o)*3600).reindex(key(-1)).values
TG=('mrel','brel','y_pts'); ok1=D.n_d5>9000
for y in TG+('xrel',):
    D['c1_'+y]=D[y].where(ok1); D['p1_']=D.n_d5.where(ok1); W=D[['pid','season','n_d5',y]].dropna(); nu=de=0
    for k in range(3): m=D[['pid','season']].merge(W.assign(season=W.season-k),on=['pid','season'],how='left'); nu=nu+(m[y]*m.n_d5).fillna(0).values; de=de+m.n_d5.fillna(0).values
    D['c3_'+y]=np.where(de>18000,nu/np.maximum(de,1),np.nan); D['p3_']=np.where(de>18000,de,np.nan)
for h in '13': z=lambda c:(D[f'c{h}_{c}']-D[f'c{h}_{c}'][D.season<2016].mean())/D[f'c{h}_{c}'][D.season<2016].std(); D[f'c{h}_mix']=(z('xrel')+z('brel'))/2
D=D.copy(); jeune=(D.car<164).values; IDX=NOUS+G['les 3 ensemble']
def appr(y,s,h,ex=[]):
    c,p=f'c{h}_{y}',f'p{h}_'; a=(D.season<=s-h)&D[c].notna()&D[p].notna(); te=D.season==s; w=D[p][a]; F=NOUS+ex; r=mk().fit(D.loc[a,F],D[c][a],ridgecv__sample_weight=w).predict(D.loc[te,F]); F=IDX+ex
    t=np.mean([lgb.train(dict(objective='l2',learning_rate=.02,num_leaves=6,min_child_samples=80,feature_fraction=.3,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbose=-1,num_threads=3,seed=k),lgb.Dataset(D.loc[a,F],D[c][a],weight=w/9000),250).predict(D.loc[te,F]) for k in range(3)],axis=0); return np.where(jeune[te],(r+t)/2,r)
P={}; zs=lambda v:(v-v.mean())/v.std()
for s in YR:
    te=np.flatnonzero(D.season==s)
    for y in TG:
        imp=y!='y_pts'; b=appr(y,s,H); V={'actuel':b,'trajectoire':appr(y,s,H,PROG)}
        if imp: V['cible xG+buts']=appr('mix',s,H); V['trajectoire + cible xG+buts']=appr('mix',s,H,PROG)
        if H==1: V['cible 3 ans']=appr(y,s,3)
        if imp and H==1: V['cible 3 ans xG+buts']=appr('mix',s,3)
        V['moyenne de toutes']=sum(zs(v) for v in list(V.values()))*b.std()/len(V)+b.mean()
        for k,v in V.items(): P.setdefault((y,k),pd.Series(np.nan,D.index)).iloc[te]=zs(v)*b.std()+b.mean()
rng=np.random.default_rng(3); RES={}
for y in TG:
    c,p_=f'c{H}_{y}',f'p{H}_'; ok=D[c].notna()&D[p_].notna()&D.season.isin(YR)
    for sub,m in(('tous',ok),('jeunes',ok&jeune),('changent equipe',ok&(D.n_team!=D.team))):
        z=D[m]; w,v=z[p_].values,z[c].values; ids,inv=np.unique(z.pid,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; BS=[np.concatenate([gr[k] for k in rng.integers(0,len(ids),len(ids))]) for _ in range(300)]; b=P[y,'actuel'][m].values; r=wr(b,v,w); bb=[wr(b[i],v[i],w[i]) for i in BS]; print(f'\nh={H} {y} {sub} n={len(z)} actuel {r:.4f}')
        for (yy,k),p in P.items():
            if yy!=y or k=='actuel' or (VAR and k not in VAR): continue
            p=p[m].values; e=wr(p,v,w)-r; ds=[wr(p[i],v[i],w[i])-q for i,q in zip(BS,bb)]; ys=sum(wr(p[z.season==s],v[z.season==s],w[z.season==s])>wr(b[z.season==s],v[z.season==s],w[z.season==s]) for s in YR); RES.setdefault((k,y!='y_pts'),[]).append(e); print(f'   {k:28s} {e:+.4f} [{np.percentile(ds,2.5):+.4f};{np.percentile(ds,97.5):+.4f}] {ys}/{len(YR)}')
print('\nMOYENNE impact',{k[0]:round(float(np.mean(e)),4) for k,e in RES.items() if k[1]},'| points',{k[0]:round(float(np.mean(e)),4) for k,e in RES.items() if not k[1]})
