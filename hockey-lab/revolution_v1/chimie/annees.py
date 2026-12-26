from eff import *
P={}
for y in range(2012,2020):
    e=pd.read_parquet(O/f'eff_{y}.parquet'); j=pd.read_parquet(R/f'lab/xg_v2/jm_{y}.parquet',columns=['pid','team','toi_ev']); t=j.groupby(['pid','team']).toi_ev.sum().reset_index().sort_values('toi_ev').groupby('pid').team.last(); e['team']=t.reindex(e.index); P[y]=e
rng=np.random.default_rng(1); L=[]
A=pd.concat([P[y].join(P[y+1],rsuffix='_n',how='inner').assign(y=y) for y in range(2012,2019)]); A=A[(A['T']>18000)&(A.T_n>18000)] if False else A[(A['T']>18000)&(A['T_n']>18000)]
A['w']=np.minimum(A['T'],A['T_n']); ch=A.team!=A.team_n; print('paires',len(A),'changent',ch.sum())
z=lambda c:A[c]-A.groupby(['y','isD'])[c].transform('mean')
for e in('own','mate','opp'):
    for o in OUT:
        u,v=z(f'{e}_{o}').to_numpy(),z(f'{e}_{o}_n').to_numpy(); r=[]
        for m in(~ch,ch):
            i=np.flatnonzero(m); w=A.w.to_numpy(); b=[(lambda k:wc(u[k],v[k],w[k]))(rng.choice(i,len(i))) for _ in range(300)]; r+= [f'{wc(u[i],v[i],w[i]):+.3f} [{np.percentile(b,2.5):+.2f};{np.percentile(b,97.5):+.2f}]']
        print(f'{e:5s}{o:7s} meme equipe {r[0]}  nouvelle equipe {r[1]}')
