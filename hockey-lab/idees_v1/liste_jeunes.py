"""Chaque idee ajoutee SEULE a v1. dev : 2016-2019. conf <groupe> : 2020-2025 (deja utilise pour v1 vs MP : preuve affaiblie)."""
import sys,pathlib; import os; MODE=sys.argv[1]; ARG=sys.argv[2:]; NORM=os.environ.get('NORM')=='1'; CIB=os.environ.get('CIB','mrel,brel,y_pts,y_toi').split(','); sys.path.append(str(pathlib.Path(__file__).parent.parent/'talent_v2')); from paths import *; V2D=V2; DOS=OUT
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
base.D=D; YR=range(2016,2020) if MODE=='dev' else range(2026,2027); G={k:G[k] for k in (ARG or G) if k in G}
def arbres(F,y):
    o=pd.Series(np.nan,index=D.index); ok=D[y].notna()&(D.n_d5>9000)
    for s in YR: a=ok&(D.season<s); te=D.season==s; o[te]=np.mean([lgb.train(dict(objective='l2',learning_rate=.02,num_leaves=6,min_child_samples=80,feature_fraction=.3,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbose=-1,num_threads=4,seed=k),lgb.Dataset(D.loc[a,F],D[y][a],weight=D.n_d5[a]/9000),250).predict(D.loc[te,F]) for k in range(3)],axis=0)
    return o
# LISTE DES JEUNES 2026-27 (genere depuis test_idees.py ; a lancer avec NORM=1, mode liste, 'les 3 ensemble')
F=NOUS+G['les 3 ensemble']; now=D.season==2026
def z(s,m): return (s-s[m].mean())/s[m].std()
T={}
for y in('mrel','brel','y_pts'):
    a=(pr(NOUS,y,YR)+arbres(F,y))/2; T[y]=a; T['v_'+y]=pr(BOX,y,YR)
m=now&(D.gp>=20); D['talent']=(z(T['mrel'],m)+z(T['brel'],m))/2; D['visible']=(z(T['v_mrel'],m)+z(T['v_brel'],m))/2; D['cache']=D.talent-D.visible
n=D[m].copy(); n['rg_talent']=(n.groupby('isD').talent.rank(pct=True)*100).round(); n['rg_points']=(n.groupby('isD').pts.rank(pct=True)*100).round(); n['pts60_prevu']=T['y_pts'][m]; n['pts60']=(n.cG+n.cA1+n.cA2)*3600/n.ctoi
q=pd.read_csv(ROOT/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid'); n['joueur']=n.pid.map(q.joueur); n['equipe']=n.pid.map(q.equipe); n['pos_']=n.isD.map({0:'A',1:'D'}); v1=pd.read_csv(ROOT/'donnees_xg/talents_caches_2026-27.csv',encoding='utf-8-sig').set_index('pid').rang_talent; n['rg_v1']=n.pid.map(v1)
j=n[n.car<164].sort_values('cache',ascending=False); c=['joueur','equipe','pos_','age','car','pts','rg_points','rg_talent','rg_v1','cache','pts60','pts60_prevu','i_vol','i_echec','i_recu']; j[['pid']+c].round(3).to_csv(ROOT/'donnees_xg/jeunes_talents_2026-27.csv',index=False,encoding='utf-8-sig')
print('jeunes',len(j)); print(j[j.rg_talent>=65].head(14)[c].round(2).to_string(index=False)); print('\nMEILLEUR TALENT, jeunes'); print(j.sort_values('talent',ascending=False).head(10)[c].round(2).to_string(index=False)); print('\nSURESTIMES'); print(j[j.rg_points>=50].tail(6)[c].round(2).to_string(index=False))
print(n[n.joueur.isin(['Jordan Spence','Justin Sourdif','Viggo Björck','Barrett Hayton','Jackson Blake'])][c].round(2).to_string(index=False))