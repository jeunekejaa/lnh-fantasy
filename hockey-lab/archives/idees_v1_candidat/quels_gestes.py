"""DEV : quels gestes comptent ? (genere depuis test_idees.py) Chaque idee ajoutee SEULE a v1. dev : 2016-2019. conf <groupe> : 2020-2025 (deja utilise pour v1 vs MP : preuve affaiblie)."""
import sys,pathlib; MODE=sys.argv[1]; ARG=sys.argv[2:]; sys.path.append(str(pathlib.Path(__file__).parent.parent/'talent_v2')); from paths import *; V2D=V2; DOS=OUT
import base; from base import *; import lightgbm as lgb,json
D=D.merge(pd.read_parquet(V2D/'cibles.parquet'),on=['season','pid'],how='left'); Q=pd.read_parquet(DOS/'gestes.parquet').fillna(0); N=[c for c in Q if c not in('pid','season','toi_fin','toi_var')]
A=sum((Q.assign(season=Q.season+k).set_index(['pid','season'])[N]*.5**k).reindex(pd.MultiIndex.from_frame(D[['pid','season']])).fillna(0) for k in(0,1,2)); A.index=D.index; h=A.toi/3600; D=D.merge(Q[['pid','season','toi_fin','toi_var']],on=['pid','season'],how='left')
for c in('vol','perte','echec','bloc','recu'): D['i_'+c]=A[c]/h
for c in('vol','perte','echec','bloc'): D['i_s_'+c]=A['s_'+c]/(A[c]+60)
D['i_mj']=(A.mg+50)/(A.mg+A.mp+100); D['i_mjv']=np.sqrt((A.mg+A.mp)/h); s5=A.d5/A.T_d5.clip(lower=1)
for c,a in(('dcle',9000),('dmene',4000),('dtire',4000),('d6def',2500),('d6att',2500),('dprol',4000)): D['i_'+c]=(A[c]+a*s5)/(A['T_'+c]+a)-s5
D['i_oz']=(A.oz+50)/(A.oz+A.dz+100); D['i_fo']=(A.oz+A.dz)/(A.d5/3600).clip(lower=.5); D['i_qopp']=A.qopp/A.d5.clip(lower=1)
G={'gestes':[c for c in D if c.startswith('i_') and c[2:].split('_')[-1] in('vol','perte','echec','bloc','recu','mj','mjv')],'confiance':['i_dcle','i_dmene','i_dtire','i_d6def','i_d6att','i_dprol','toi_fin','toi_var'],'contexte':['i_oz','i_fo','i_qopp']}; G['les 3 ensemble']=sum(G.values(),[])
if (DOS/'avant.parquet').exists(): B=pd.read_parquet(DOS/'avant.parquet'); D=D.merge(B,on=['pid','season'],how='left'); G['avant la LNH']=[c for c in B if c.startswith('n0_')]; G['tout']=G['les 3 ensemble']+G['avant la LNH']
for g in G.values(): D[g]=D[g].replace([np.inf,-np.inf],np.nan).fillna(D[g].median())
base.D=D; YR=range(2016,2020) if MODE=='dev' else range(2020,2026); G=G if MODE=='dev' else {k:G[k] for k in ARG}
g=G['gestes']; SG={'comptes (vols, pertes, mises, blocs)':['i_vol','i_perte','i_echec','i_bloc','i_recu'],'suite 10 s apres le geste':[c for c in g if '_s_' in c],'mises au jeu':['i_mj','i_mjv'],'vols+pertes seuls':['i_vol','i_perte'],'mises en echec+blocs seuls':['i_echec','i_bloc','i_recu']}; rng=np.random.default_rng(9)
for y in('mrel','brel'):
    v1=pr(NOUS,y,YR); m=D[y].notna()&(D.n_d5>9000)&D.season.isin(YR); z=D[m]; w,v=z.n_d5.values,z[y].values; ids,inv=np.unique(z.pid,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; BS=[np.concatenate([gr[k] for k in rng.integers(0,len(ids),len(ids))]) for _ in range(300)]; b=v1[m].values
    for k,c in SG.items(): p=pr(NOUS+c,y,YR)[m].values; d=[wr(p[i],v[i],w[i])-wr(b[i],v[i],w[i]) for i in BS]; print(f'{y} {k:40s} {wr(p,v,w)-wr(b,v,w):+.4f} [{np.percentile(d,2.5):+.4f};{np.percentile(d,97.5):+.4f}]')
    a=D[y].notna()&(D.n_d5>9000)&(D.season<2020); f=mk().fit(D.loc[a,NOUS+g],D.loc[a,y],ridgecv__sample_weight=D.n_d5[a]); co=pd.Series(f[-1].coef_[-len(g):],index=g); print('   sens (1 ecart-type) :',co.round(3).to_dict())