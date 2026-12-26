from dev import *; import lightgbm as lgb
T=[2016,2017,2018,2019]; te=D[D.season.isin(T)].sort_values('season',kind='stable'); y=te.win.values
S1=SETS['equipe+joueurs soir (r)']; S2=SETS['tout']; S3=SETS['joueurs seuls (r)']; out={}
def add(n,f): out[n]=np.concatenate([f(D[D.season<s],D[D.season==s]) for s in T])
for C in(.001,.003,.01,.05): add(f'soir C={C}',lambda a,b:fp(a,b,S1,'log',C)); add(f'tout C={C}',lambda a,b:fp(a,b,S2,'log',C))
def gb(a,b,c=S2):
    P=dict(objective='binary',learning_rate=.02,num_leaves=6,min_child_samples=200,feature_fraction=.3,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbose=-1,num_threads=6); return np.mean([lgb.train({**P,'seed':k},lgb.Dataset(a[c],a.win),150).predict(b[c]) for k in range(4)],axis=0)
add('arbres',gb)
def rec(a,b): w=.85**(a.season.max()-a.season); return make_pipeline(StandardScaler(),LogisticRegression(C=.003,max_iter=500)).fit(a[S2],a.win,logisticregression__sample_weight=w).predict_proba(b[S2])[:,1]
add('tout C=.003 poids recents',rec)
add('marge tout',lambda a,b:fp(a,b,S2,'marge'))
out['MELANGE log+marge']=(out['tout C=0.003']+out['marge tout'])/2; out['MELANGE log+marge+arbres']=(out['tout C=0.003']+out['marge tout']+out['arbres'])/3
for n,p in out.items(): print(f'{n:28s} {br(p,y).mean():.5f} ll {-np.log(np.where(y==1,p,1-p)).mean():.5f} par saison',*[f'{br(p,y)[te.season==s].mean():.4f}' for s in T])
# meme matchs que V2.1 ? controle : seules les variables matin
add('matin tout',lambda a,b:fp(a,b,[c.replace('r_','e_') if c.startswith('r_') else c for c in S2],'log',.003)); print('matin',br(out['matin tout'],y).mean().round(5))
