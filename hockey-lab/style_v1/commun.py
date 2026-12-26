"""Chaque idee ajoutee SEULE a v1. dev : 2016-2019. conf <groupe> : 2020-2025 (deja utilise pour v1 vs MP : preuve affaiblie)."""
import sys,pathlib; import os; MODE='dev'; ARG=[]; NORM=True; CIB=os.environ.get('CIB','mrel,brel,y_pts,y_toi').split(','); sys.path.append(str(pathlib.Path(__file__).parent.parent/'talent_v2')); from paths import *; V2D=V2; DOS=ID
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
if NORM:
    for c in {x for g in G.values() for x in g if not x.startswith('n0_')}: q=D.groupby(['season','isD'])[c]; D[c]=((D[c]-q.transform('mean'))/q.transform('std')).clip(-3.5,3.5).fillna(0)
base.D=D; YR=range(2016,2020) if MODE=='dev' else range(2020,2026); G={k:G[k] for k in (ARG or G) if k in G}
