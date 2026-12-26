"""Comptes par joueur-saison qui decrivent COMMENT il produit. Donnees LNH + notre xG (v2.2)."""
import time,numpy as np,pandas as pd; from concurrent.futures import ThreadPoolExecutor; from paths import *
C=['season','game','t','team','shooter','goal','ev','type','X','Y','dist','sk_for','sk_ag','en','own_en','reb','royal','xg_cal']+[f'F{i}' for i in range(6)]+[f'A{i}' for i in range(6)]
X=pd.read_parquet(XG/'xg_final.parquet',columns=C); X=X[X.en==0]
def an(y):
    x=X[X.season==y].sort_values(['game','t'],kind='stable').copy(); t=pd.read_parquet(XG/f'tirs_{y}.parquet',columns=['game','t','shooter','X','Y','tzone']).drop_duplicates(['game','t','shooter','X','Y']); x=x.merge(t,on=['game','t','shooter','X','Y'],how='left')
    e=(x.sk_for==5)&(x.sk_ag==5)&(x.own_en==0); p=(x.sk_for>x.sk_ag)&(x.own_en==0); s=x.xg_cal
    assert x.tzone.isna().mean()<.01,x.tzone.isna().mean(); nx=x.shift(-1); cree=(nx.game==x.game)&(nx.team==x.team)&(nx.reb==1)&((nx.t-x.t)<=3)               # son tir a donne un rebond a son equipe
    slot=(x.X.between(69,89))&(x.Y.abs()<=np.where(x.X>=83,9,22)); loin=x.dist>30; net=x.ev!='missed-shot'
    V=dict(tir=e,xg=s*e,gros=e&(s>=.15),slot=e&slot,reb=e&(x.reb==1),vite=e&(x.tzone<=7),croise=e&(x.royal==1),dev=e&x.type.astype(str).isin(['tip-in','deflected']),rcree=e&cree,but=e*x.goal,
           a_tir=x.goal*0+1,a_xg=s,a_but=x.goal,a_net=net,l_tir=loin,l_xg=s*loin,l_but=x.goal*loin,p_tir=~loin,p_xg=s*~loin,p_but=x.goal*~loin,an_tir=p,an_xg=s*p,an_but=x.goal*p,an_gros=p&(s>=.15))
    g=pd.DataFrame({k:np.asarray(v,float) for k,v in V.items()}).groupby(x.shooter.values).sum(); g.index.name='pid'
    # sur la glace a 5c5 : chances des COEQUIPIERS (pas les siennes)
    f=x[e]; L=pd.concat([f[[f'F{i}','shooter','xg_cal','goal']].set_axis(['pid','sh','x','b'],axis=1) for i in range(6)]); L=L[L.pid>0]; o=L[L.pid!=L.sh].assign(g=lambda d:d.x>=.15).groupby('pid').agg(c_xg=('x','sum'),c_but=('b','sum'),c_tir=('x','size'),c_gros=('g','sum')); g=g.join(o,how='outer')
    L=pd.concat([f[[f'A{i}','xg_cal','goal']].set_axis(['pid','x','b'],axis=1) for i in range(6)]); g=g.join(L[L.pid>0].assign(g=lambda d:d.x>=.15).groupby('pid').agg(d_tir=('x','size'),d_xg=('x','sum'),d_gros=('g','sum'),d_but=('b','sum')),how='outer')
    j=pd.read_parquet(XG/f'jm_{y}.parquet'); j=j[j.pos!='G']; b=j.groupby('pid').agg(gp=('toi','size'),toi=('toi','sum'),ev=('toi_ev','sum'),pp=('toi_pp','sum'),sh=('toi_sh','sum'),B=('G','sum'),A1=('A1','sum'),A2=('A2','sum'))
    # temps d'AN de l'equipe dans ses matchs, passes par situation
    tp=j.groupby(['game','team']).toi_pp.sum()/5; b['an_eq']=j.assign(q=tp.reindex(pd.MultiIndex.from_frame(j[['game','team']])).values).groupby('pid').q.sum()
    return b.join(g).fillna(0).assign(season=y).reset_index()
if __name__=='__main__':
    t0=time.time()
    with ThreadPoolExecutor(4) as ex: R=pd.concat(ex.map(an,range(2012,2027)),ignore_index=True)
    B=pd.read_parquet(OUT/'bruts.parquet'); R=R.merge(B,on=['season','pid'],how='left').fillna(0)
    for k in [c for c in B if c not in('season','pid')]:                       # la LNH note plus ou moins genereusement selon l'annee : meme moyenne pour toutes les saisons
        r=R.groupby('season')[k].sum()/R.groupby('season').toi.sum(); R[k]*=R.season.map(r.mean()/r)
    R.to_parquet(OUT/'mesures.parquet'); print(R.shape,f'{time.time()-t0:.0f}s'); print(R[(R.pid==8481540)&(R.season>=2025)].T.to_string())