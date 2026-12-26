"""Effet complet : buts accordes moins buts attendus des PREMIERS tirs seulement (les rebonds donnes comptent contre le gardien). 2012-2019. Et intervalle du gel chez ceux qui changent de club."""
from mesure import *
X=pd.read_parquet(XGF,columns=['season','game','goalie','opp','goal','xg_tal','en','reb']); X=X[(X.season<2020)&(X.en==0)&(X.goalie>0)]; rng=np.random.default_rng(2)
l=X.groupby('season')[['goal','xg_tal']].sum(); X['x']=X.xg_tal*X.season.map(l.goal/l.xg_tal); X['p']=X.x*(X.reb==0); q=X.groupby('season')[['goal','p']].sum(); X['p']*=X.season.map(q.goal/q.p)
X['r']=X.x-X.goal; X['c']=X.p-X.goal; X['reb_']=X.p-X.x
def stats(S,nm,unite=1.):
    """S : pid season team v n"""
    J=S.merge(S.assign(season=S.season-1),on=['goalie','season'],suffixes=('','2')); ch=(J.team!=J.team2).values; o=[]
    for k in(np.ones(len(J),bool),ch):
        K=J[k]; ids=K.goalie.unique(); ix={g:np.where(K.goalie==g)[0] for g in ids}; f=lambda i:np.corrcoef(K.v.values[i],K.v2.values[i])[0,1]; b=[f(np.concatenate([ix[g] for g in rng.choice(ids,len(ids))])) for _ in range(1000)]; o.append(f'{f(np.arange(len(K))):+.2f} [{np.percentile(b,2.5):+.2f};{np.percentile(b,97.5):+.2f}] n{len(K)}')
    r=np.corrcoef(J.v,J.v2)[0,1]; print(f'{nm:34s} an+1 {o[0]} | change de club {o[1]} | ecart-type stable {S.v.std()*np.sqrt(max(r,0))*unite:.4f}')
A=X.groupby(['goalie','season']).agg(r=('r','sum'),c=('c','sum'),d=('reb_','sum'),n=('r','size'),team=('opp',lambda s:s.mode()[0])).reset_index(); A=A[A.n>=800]
for c,nm in(('r','arret seul (buts/2000 tirs)'),('c','effet complet (buts/2000 tirs)'),('d','rebonds donnes (buts/2000 tirs)')): stats(A.assign(v=2000*A[c]/A.n),nm)
g=lire(range(2010,2020)); g['saves']=g.n_gel; tm=g.groupby(['goalie','season']).team.agg(lambda s:s.mode()[0]).rename('team')
for m in('gel','g_perte','rate'):
    S=g.groupby(['goalie','season']).agg(r=('r_'+m,'sum'),n=('n_'+m,'sum'),k=('saves','sum')).join(tm).reset_index(); S=S[S.k>=500]; stats(S.assign(v=S.r/S.n),m)
Z=mesures(); print(len(Z),'mesures',{k:(len(v),v.index.get_level_values(1).min(),v.index.get_level_values(1).max()) for k,v in Z.items() if k in('gel','xg5','rate')})
