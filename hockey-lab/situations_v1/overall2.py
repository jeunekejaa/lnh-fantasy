"""Overall v2 : le jeu a 5c5 (attaque et defense) prevu par un melange de trois recettes au lieu d'une. overall2.py dev (2017-2019) | conf (2020-2025)
A = recette actuelle (NOUS), B = NOUS + toutes les mesures des cases, C = arbres sur les memes. Melange = moyenne simple, en buts par 60 min. Aucun poids regle."""
import sys,pathlib; QUAND=sys.argv[1]; R0=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R0/'cases_v1')); sys.argv=['x','dev']; from cases import *; import lightgbm as lgb
YR=range(2017,2020) if QUAND=='dev' else range(2020,2026); XB=pd.concat([D[NOUS],F.add_prefix('f_')],axis=1); rng=np.random.default_rng(6)
def arbres(y,yrs):
    o=pd.Series(np.nan,D.index); ok=D[y].notna()&(D.n_d5>9000)
    for s in yrs: a=ok&(D.season<s); te=D.season==s; sd=D[y][a].std(); o[te]=lgb.LGBMRegressor(n_estimators=250,learning_rate=.03,num_leaves=8,min_child_samples=80,subsample=.7,subsample_freq=1,colsample_bytree=.4,reg_lambda=20,verbose=-1,n_jobs=2,random_state=1).fit(XB[a],D[y][a]/sd,sample_weight=D.n_d5[a]/D.n_d5[a].mean()).predict(XB[te])*sd
    return o
def trois(yrs):
    R={}
    for y in('n_so','n_sd'):
        ok=D[y].notna()&(D.n_d5>9000); b=pd.Series(np.nan,D.index)
        for s in yrs: a=ok&(D.season<s); te=D.season==s; b[te]=mk().fit(XB[a],D[y][a],ridgecv__sample_weight=D.n_d5[a]).predict(XB[te])
        R[y]=dict(actuel=pr(NOUS,y,yrs),riche=b,arbres=arbres(y,yrs)); R[y]['melange']=sum(R[y].values())/3
    return R
if __name__=='__main__':
    R=trois(YR); V_={'attaque 5c5':('n_so',D.n_so,1),'defense 5c5':('n_sd',D.n_sd,1)}; J_=[(k,{m:R[a][m] for m in R[a]},y) for k,(a,y,_) in V_.items()]+[('diff. de buts',{m:R['n_so'][m]-R['n_sd'][m] for m in R['n_so']},D.y_net)]
    for k,P_,y in J_:
        for d,nm in((0,'att.'),(1,'def.')):
            m=D.season.isin(YR)&(D.isD==d)&y.notna()&(D.n_d5>9000)&(D.gp>=20); c=lambda s:(s-s[m].groupby(D.season).transform('mean'))[m].values; w=D.n_d5[m].values; Y=c(y); q={n:c(v) for n,v in P_.items()}; ids,inv=np.unique(D.pid[m],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; e=[(lambda i:wr(q['melange'][i],Y[i],w[i])-wr(q['actuel'][i],Y[i],w[i]))(np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))])) for _ in range(300)]
            print(f'{QUAND} {k:14s} {nm} '+' '.join(f'{n} {wr(v,Y,w):.3f}' for n,v in q.items())+f' | gain [{np.percentile(e,2.5):+.3f};{np.percentile(e,97.5):+.3f}]',flush=True)