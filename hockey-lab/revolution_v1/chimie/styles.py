"""(d) Roche-papier-ciseaux : une equipe a-t-elle un style qui en bat une autre au-dela des forces ? Cibles : ecart de xG et ecart de buts du match (sans filet desert)."""
from com import *
from sklearn.linear_model import RidgeCV
rng=np.random.default_rng(4); ALL=[]
def jeux(y):
    x=pd.read_parquet(R/'lab/xg_v2/xg_final.parquet',columns=['season','game','team','opp','home','goal','xg_cal','dist','isD','reb','en'],filters=[('season','==',y)]); x=x[x.en==0]; g=x.groupby(['game','team','opp','home']).agg(gf=('goal','sum'),xf=('xg_cal','sum'),n=('goal','size'),dist=('dist','sum'),dt=('isD','sum'),reb=('reb','sum')).reset_index()
    e=pd.read_parquet(E/f'ev_{y}.parquet',columns=['game','own','typ']); k=e[e.typ.isin(['hit','giveaway','takeaway','penalty','blocked-shot'])].groupby(['game','own','typ']).size().unstack(fill_value=0).reset_index().rename(columns={'own':'team'}); g=g.merge(k,on=['game','team'],how='left').fillna(0); h=g.merge(g,left_on=['game','team'],right_on=['game','opp'],suffixes=('','_a')); return h[h.home==1].assign(y=y)
def force(D,m,c,lam=4.):
    ids=np.unique(np.concatenate([D.team,D.opp])); n=len(ids); X=np.zeros((len(D),n+1)); r=np.arange(len(D)); X[r,np.searchsorted(ids,D.team)]=1; X[r,np.searchsorted(ids,D.opp)]-=1; X[:,n]=1; G=X[m].T@X[m]+np.diag([lam]*n+[0]); return X@np.linalg.solve(G,X[m].T@c[m])
ST=['n','qual','dist','dt','reb','hit','giveaway','takeaway','penalty','blocked-shot','n_a','qual_a']; res=[]
for y in range(2012,2020):
    D=jeux(y).sort_values('game').reset_index(drop=True); D['dx'],D['dg']=D.xf-D.xf_a,D.gf-D.gf_a; pair=np.minimum(D.team,D.opp)*1000+np.maximum(D.team,D.opp); D['pair']=pair; D['sg']=np.where(D.team<D.opp,1,-1); k=D.groupby('pair').cumcount(); D['k']=k; odd=(D.game%2==1).to_numpy()
    for c in('dx','dg'):
        v=D[c].to_numpy(float); al=np.ones(len(D),bool); f=force(D,al,v); D['e_'+c]=v-f; s=(v-f).std()
        def cv(e):
            q=pd.DataFrame(dict(p=pair,k=k%2,e=e*D.sg)).groupby(['p','k']).e.mean().unstack().dropna(); return q[0].to_numpy(),q[1].to_numpy()
        a,b=cv(D['e_'+c]); nu=[]
        for _ in range(20): sv=f+rng.normal(0,s*1.02,len(D)); a0,b0=cv(sv-force(D,al,sv)); nu.append((a0*b0).mean())
        res.append(pd.DataFrame(dict(y=y,c=c,ab=a*b,nul=np.mean(nu),aa=(a*a+b*b)/2)))
        D['o_'+c]=v-force(D,~odd,v)  # reste des matchs impairs contre la force mesuree sur les pairs
    # style mesure sur les matchs pairs seulement
    L=pd.concat([D[~odd],D[~odd].rename(columns=lambda z:{'team':'opp','opp':'team'}.get(z,z[:-2] if z.endswith('_a') and z[:-2] in D else z+'_a' if z+'_a' in D else z)).loc[:,lambda q:~q.columns.duplicated()]]); t=L.groupby('team')[['n','xf','dist','dt','reb','hit','giveaway','takeaway','penalty','blocked-shot','n_a','xf_a']].mean(); t['qual'],t['qual_a']=t.xf/t.n,t.xf_a/t.n_a
    for z in('dist','dt','reb'): t[z]/=t.n
    t=((t-t.mean())/t.std())[ST]; a,b=t.reindex(D.team).to_numpy(),t.reindex(D.opp).to_numpy(); I,J=np.triu_indices(len(ST),1); X=a[:,I]*b[:,J]-a[:,J]*b[:,I]; ALL.append((y,X[odd],D.loc[odd,['o_dx','o_dg','pair']]))
r=pd.concat(res)
for c,q in r.groupby('c'):
    v=(q.ab-q.nul).to_numpy(); B=[rng.choice(v,len(v)).mean() for _ in range(2000)]; sg=lambda u:np.sign(u)*np.sqrt(abs(u)); print(c,'paires',len(q),'r brut',round(q.ab.mean()/q.aa.mean(),3),'nul',round(q.nul.mean()/q.aa.mean(),3),'variance du style-contre-style',round(v.mean(),4),'-> ecart-type par match',round(sg(v.mean()),3),[round(sg(np.percentile(B,z)),3) for z in(2.5,97.5)])
for c in('o_dx','o_dg'):
    P,Y=[],[]
    for y in range(2016,2020):
        Xt=np.concatenate([X for s,X,_ in ALL if s<y]); yt=np.concatenate([d[c] for s,_,d in ALL if s<y]); m=RidgeCV(np.logspace(1,6,11)).fit(Xt,yt); s,X,d=[q for q in ALL if q[0]==y][0]; P.append(m.predict(X)-m.intercept_); Y.append(d[c]-d[c].mean())
    P,Y=np.concatenate(P),np.concatenate(Y); B=[(lambda i:np.corrcoef(P[i],Y[i])[0,1])(rng.integers(0,len(P),len(P))) for _ in range(1000)]; print(c,'prevoir par les styles 2016-2019 n',len(P),'r',round(np.corrcoef(P,Y)[0,1],4),np.percentile(B,[2.5,97.5]).round(3))
