"""Jumeaux de style : meme position, age proche, style proche, dans le PASSE seulement. Leur suite aide-t-elle a prevoir celle du joueur ?
h=1 : saison suivante ; h=3 : moyenne des 3 saisons suivantes (jumeaux dont les 3 ans sont deja joues). style.py dev|conf h [metrique K poids]"""
from commun import *; MODE,H=sys.argv[1],int(sys.argv[2]); REG=sys.argv[3:]
YR={('dev',1):range(2016,2020),('dev',3):range(2017,2020),('conf',1):range(2020,2026),('conf',3):range(2020,2024)}[MODE,H]
STY=['xev_60','ch_60','fen_60','xpp_60','G_60','A1_60','A2_60','mult','toi_ev_m','toi_pp_m','toi_sh_m','pc_60','pd_60','ev_o0','ev_d0','rf','ra','i_vol','i_perte','i_echec','i_bloc','i_recu','i_mj','i_mjv','i_oz','n0_taille','n0_lpick']
q=D.groupby(['season','isD']); Z=pd.DataFrame({c:((D[c]-q[c].transform('mean'))/q[c].transform('std')).clip(-3,3) for c in STY}).fillna(0).to_numpy(); IDX=NOUS+G['les 3 ensemble']; TG=('mrel','brel','y_pts')
for y in TG:
    if H==1: D['c_'+y]=D[y].where(D.n_d5>9000); D['p_'+y]=D.n_d5.where(D.n_d5>9000)
    else:
        W=D[['pid','season','n_d5',y]].dropna(); nu=de=0
        for k in range(3): m=D[['pid','season']].merge(W.assign(season=W.season-k),on=['pid','season'],how='left'); nu=nu+(m[y]*m.n_d5).fillna(0).values; de=de+m.n_d5.fillna(0).values
        D['c_'+y]=np.where(de>18000,nu/np.maximum(de,1),np.nan); D['p_'+y]=np.where(de>18000,de,np.nan)
D=D.copy(); jeune=(D.car<164).values
def actuel(y,s):                                                             # modele actuel : v1 pour les veterans, arbres + idees pour les jeunes
    a=(D.season<=s-H)&D['c_'+y].notna(); te=D.season==s; w=D['p_'+y][a]; r=mk().fit(D.loc[a,NOUS],D['c_'+y][a],ridgecv__sample_weight=w).predict(D.loc[te,NOUS])
    t=np.mean([lgb.train(dict(objective='l2',learning_rate=.02,num_leaves=6,min_child_samples=80,feature_fraction=.3,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbose=-1,num_threads=3,seed=k),lgb.Dataset(D.loc[a,IDX],D['c_'+y][a],weight=w/9000),250).predict(D.loc[te,IDX]) for k in range(3)],axis=0); return np.where(jeune[te],(r+t)/2,r)
def jumeaux(s,met,te=None):
    a=np.flatnonzero((D.season<=s-H)&D.c_mrel.notna()); te=np.flatnonzero(D.season==s) if te is None else te; w=np.ones(len(STY))
    if met=='appris': w=np.mean([np.abs(mk().fit(Z[a],D['c_'+y].values[a],ridgecv__sample_weight=D['p_'+y].values[a])[-1].coef_)/np.nanstd(D['c_'+y].values[a]) for y in TG],axis=0); w=w/w.mean()
    A,B=Z[te]*np.sqrt(w),Z[a]*np.sqrt(w); d=((A**2).sum(1)[:,None]+(B**2).sum(1)[None]-2*A@B.T)/len(STY); g=(D.age.values[te][:,None]-D.age.values[a][None]); d=d+(g/1.5)**2*.5+((D.lcar.values[te][:,None]-D.lcar.values[a][None])**2)*.15; d[D.isD.values[te][:,None]!=D.isD.values[a][None]]=1e9; d[D.pid.values[te][:,None]==D.pid.values[a][None]]=1e9; return te,a,d
def suite(y,te,a,d,K):
    o=np.argsort(d,axis=1)[:,:K]; dd=np.take_along_axis(d,o,1); w=np.exp(-dd/np.median(dd))*D['p_'+y].values[a][o]; return (w*D['c_'+y].values[a][o]).sum(1)/w.sum(1)
if __name__=='__main__':
    GR=[(m,K,p) for m in('egal','appris') for K in(40,120) for p in(.3,.6)] if not REG else [(REG[0],int(REG[1]),float(REG[2]))]; P={}
    for s in YR:
        ba={y:actuel(y,s) for y in TG}; te=np.flatnonzero(D.season==s)
        for y in TG: P.setdefault((y,'actuel'),pd.Series(np.nan,D.index)).iloc[te]=ba[y]
        for m in {g[0] for g in GR}:
            _,a,d=jumeaux(s,m)
            for K in {g[1] for g in GR}:
                for y in TG:
                    n=suite(y,te,a,d,K); P.setdefault((y,f'jumeaux seuls {m}/{K}'),pd.Series(np.nan,D.index)).iloc[te]=n; u=(n-n.mean())/n.std()*ba[y].std()+ba[y].mean()
                    for g in GR:
                        if g[:2]==(m,K): P.setdefault((y,f'{m}/{K}/{g[2]}'),pd.Series(np.nan,D.index)).iloc[te]=(1-g[2])*ba[y]+g[2]*u
    rng=np.random.default_rng(3); RES={}
    for y in TG:
        ok=D['c_'+y].notna()&D.season.isin(YR)
        for sub,m in(('tous',ok),('jeunes',ok&jeune)):
            z=D[m]; w,v=z['p_'+y].values,z['c_'+y].values; ids,inv=np.unique(z.pid,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; BS=[np.concatenate([gr[k] for k in rng.integers(0,len(ids),len(ids))]) for _ in range(300)]; b=P[y,'actuel'][m].values; r=wr(b,v,w); bb=[wr(b[i],v[i],w[i]) for i in BS]; print(f'\nh={H} {y} {sub} n={len(z)} actuel {r:.4f}')
            for (yy,k),p in P.items():
                if yy!=y or k=='actuel': continue
                p=p[m].values; e=wr(p,v,w)-r; ds=[wr(p[i],v[i],w[i])-c for i,c in zip(BS,bb)]; ys=sum(wr(p[z.season==s],v[z.season==s],w[z.season==s])>wr(b[z.season==s],v[z.season==s],w[z.season==s]) for s in YR); RES.setdefault(k,[]).append(e); print(f'   {k:28s} {e:+.4f} [{np.percentile(ds,2.5):+.4f};{np.percentile(ds,97.5):+.4f}] {ys}/{len(YR)}')
    print('\nMOYENNE (6 lectures)',{k:round(float(np.mean(e)),4) for k,e in sorted(RES.items(),key=lambda q:-np.mean(q[1]))})
