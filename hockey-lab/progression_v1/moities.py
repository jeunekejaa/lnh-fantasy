"""Chaque joueur-saison coupe en deux moities : impact relatif (xG maison et buts, avec/sans lui), temps de glace, production."""
import numpy as np,pandas as pd; from concurrent.futures import ProcessPoolExecutor; from paths import *
def f(y):
    J=pd.read_parquet(XG/f'jm_{y}.parquet',columns=['game','date','pid','home','pos','toi','toi_ev','G','A1','A2']); J=J[J.pos!='G']; S=pd.read_parquet(MV/f'seq_{y}.parquet'); S=S[(S.gh==1)&(S.ga==1)&(S.nh==5)&(S.na==5)]; T=S.groupby('game')[['dur','bh','ba','xh','xa']].sum()
    L=pd.concat([S[['game',f'{p}{i}','dur',*c]].set_axis(['game','pid','d','bf','bc','xf','xc'],axis=1) for p,c in(('h',('bh','ba','xh','xa')),('a',('ba','bh','xa','xh'))) for i in range(5)]).groupby(['game','pid']).sum()
    X=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','shooter','xg_cal'],filters=[('season','==',y)]).groupby(['game','shooter']).xg_cal.sum().rename('ix')
    J=J.merge(L,left_on=['game','pid'],right_index=True,how='left').merge(T.add_prefix('T'),left_on='game',right_index=True,how='left').merge(X,left_on=['game','pid'],right_index=True,how='left').fillna(0); s=np.where(J.home==1,1,-1); J['tb']=s*(J.Tbh-J.Tba); J['tx']=s*(J.Txh-J.Txa); J['db']=J.bf-J.bc; J['dx']=J.xf-J.xc; J['pt']=J.G+J.A1+J.A2; J['un']=1; J=J.sort_values(['date','game']); J['h']=(J.groupby('pid').cumcount()>=J.groupby('pid').pid.transform('size')/2)*1
    g=J.groupby(['pid','h'])[['d','db','dx','Tdur','tb','tx','toi','toi_ev','pt','ix','un']].sum().reset_index(); g['season']=y; return g
if __name__=='__main__':
    with ProcessPoolExecutor(5) as ex: R=pd.concat(ex.map(f,range(2012,2027)))
    R.to_parquet(OUT/'moities.parquet'); print(R.shape)
