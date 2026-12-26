"""mesures() : dict nom -> Series (pid, season), saisons 2012 a 2026 (les buts attendus n'existent pas avant 2012). Chaque valeur n'utilise que la saison et les deux d'avant. Ne juge rien.
mult_* : ce que gagnent les coequipiers (par coequipier, en part du taux moyen). etouffe_* : ce que perdent les adversaires. etouffe_vedettes : effet de plus contre le 20 % des meilleurs. autres : total des 4 coequipiers + 5 adversaires, xG/60."""
from eff import *
def annee(y):
    f=O/f'an_{y}.parquet'
    if f.exists(): return pd.read_parquet(f)
    p=prep(y); N=p['N']; m=np.ones(len(p['d']),bool); C,T=fit(p,m); own,mt,op,zc=C[:N],C[N:2*N],C[2*N:3*N],C[3*N:]; A,d=p['A'],p['d']; q=pd.DataFrame({'T':T,'isD':p['isD']},index=pd.Index(p['ids'],name='pid'))
    for j,o in enumerate(OUT): q['own_'+o]=own[:,j]/p['ref'][j]; q['mult_'+o]=mt[:,j]/p['ref'][j]; q['etouffe_'+o]=-op[:,j]/p['ref'][j]
    q['autres']=(4*mt[:,1]-5*op[:,1])*3600; q['autres_tirs']=(4*mt[:,0]-5*op[:,0])*3600
    xr=np.bincount(A.ravel(),p['raw'][...,1].ravel(),N)/np.maximum(T,1); nv=own[:,1]+np.where(p['isD'],xr[p['isD']].mean(),xr[~p['isD']].mean()); k=T>18000; o=np.argsort(-np.where(k,nv,-9)); star=np.zeros(N,bool); star[o[:k.sum()//5]]=True
    num=np.zeros(N); den=np.zeros(N)
    for s in(0,1):
        me,ad=slice(5*s,5*s+5),slice(5*(1-s),5*(1-s)+5); a,b=A[:,me],A[:,ad]; mu=own[a,1]+(mt[a,1].sum(1)[:,None]-mt[a,1])+op[b,1].sum(1)[:,None]+(ctrl(p['S'],s)@zc[:,1])[:,None]; e=(p['V'][:,me,1]-mu*d[:,None])*star[a]; v=star[a].sum(1)*d
        for i in range(5): num+=np.bincount(b[:,i],e.sum(1),N); den+=np.bincount(b[:,i],v,N)
    q['ved_n'],q['ved_t']=-num/p['ref'][1],den; q.to_parquet(f); return q
def mesures(ans=range(2012,2027),k=30000):
    Q=pd.concat([annee(y).assign(season=y) for y in ans]).reset_index().set_index(['pid','season']); out={}; sh=lambda n,d,K:cum(n,d,K,Q)
    for c in[f'{a}_{o}' for a in('mult','etouffe') for o in OUT]+['autres','autres_tirs']: out[c]=sh(Q[c]*Q['T'],Q['T'],k)
    out['etouffe_vedettes']=sh(Q.ved_n,Q.ved_t,60000); return out
def cum(n,d,K,Q):
    z=pd.DataFrame(dict(n=n,d=d)); f=lambda i:(z.reset_index().assign(season=lambda v:v.season+i).set_index(['pid','season'])*.5**i).reindex(z.index).fillna(0); s=f(0)+f(1)+f(2); g=[Q.index.get_level_values(1),Q.isD.to_numpy()]; m=s.groupby(g).transform('sum'); mo=m.n/m.d; return (s.n+K*mo)/(s.d+K)-mo
if __name__=='__main__':
    M=mesures(range(2012,2020)); sys.path.insert(0,str(R/'revolution_v1')); from banc import juge
    cas=('defense','net','attaque','passes')
    for nom,L in(('multiplicateur',['mult_tirs','mult_xg','mult_qual']),('etouffeur',['etouffe_tirs','etouffe_xg','etouffe_qual','etouffe_vedettes']),('gestes provoques',['mult_rev','mult_vol','etouffe_rev','etouffe_vol','etouffe_pen','mult_pen']),('autres',['autres']),('tout',list(M))): print('==',nom); juge({c:M[c] for c in L},cas)

