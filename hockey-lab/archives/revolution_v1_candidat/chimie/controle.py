from mesures import *
sys.path.insert(0,str(R/'revolution_v1')); from banc import juge,D,key,T as TT
import duo
Yr=range(2012,2020); M=mesures(Yr); f=O/'temoin_def.parquet'
if not f.exists():
    q=[]
    for y in Yr:
        p=duo.base(y); m=np.ones(len(p['g']),bool); duo.SD=np.array([[1.,1.],[.08,.08]]); b=duo.regr(p,m,p['Y']); N=p['N']; q.append(pd.DataFrame(dict(pid=p['ids'],season=y,dt=-b[N:2*N,0]*3600,dx=-b[N:2*N,1]*3600,T=np.bincount(p['A'].ravel(),np.repeat(p['d'],10),N),isD=p['isD'])))
    pd.concat(q).to_parquet(f)
q=pd.read_parquet(f).set_index(['pid','season']); tm={'temoin_tirs':cum(q['dt']*q['T'],q['T'],30000,q),'temoin_xg':cum(q.dx*q['T'],q['T'],30000,q)}
E4=['etouffe_tirs','etouffe_xg','etouffe_qual','etouffe_vedettes']
# moyenne d'equipe et ecart a l'equipe
eq={}; inn={}
for c in E4[:3]:
    s=M[c].reindex(key); g=pd.Series(s.to_numpy(),D.index); t=g.groupby([D.season,D.team]).transform('mean'); eq['eq_'+c]=pd.Series(t.to_numpy(),key); inn['dans_'+c]=pd.Series((g-t).to_numpy(),key)
print('changent equipe',(D.n_team!=D.team).mean())
for nom,L in(('tirs seul',{c:M[c] for c in E4[:1]}),('xg seul',{c:M[c] for c in E4[1:2]}),('qualite',{c:M[c] for c in E4[2:3]}),('vedettes seul',{c:M[c] for c in E4[3:]}),('TEMOIN impact defensif ordinaire refait',tm),('temoin + etouffeur',{**tm,**{c:M[c] for c in E4}}),('moyenne equipe',eq),('ecart a son equipe',inn)): print('==',nom); juge(L,('defense','net'))
