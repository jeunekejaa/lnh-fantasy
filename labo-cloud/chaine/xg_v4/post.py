"""Apres le modele : (1) xg_cal = niveau recale sur les matchs deja joues ; (2) xg_tal = avec talent du tireur (historique anterieur, retreci).
xg_cal sert a mesurer les CHANCES (projections, cartes) ; xg_tal sert a predire LE BUT."""
import sys, numpy as np, pandas as pd
from paths import OUT
KT=60.; KN=1500.
lo=lambda p:np.log(p/(1-p)); ex=lambda z:1/(1+np.exp(-z))
def post(ys,KT=KT,KN=KN):
    ys=[y for y in ys if (OUT/f'xg_{y}.parquet').exists()]   # (chaine) saisons presentes seulement
    s=pd.concat([pd.read_parquet(OUT/f'xg_{y}.parquet') for y in ys],ignore_index=True)
    g=s.groupby(['season','game']).agg(b=('goal','sum'),x=('xg','sum')).reset_index(); c=g.groupby('season')[['b','x']].cumsum()-g[['b','x']]
    g['niv']=np.log((c.b+KN)/(c.x+KN)); s=s.merge(g[['game','niv']],on='game'); s['xg_cal']=ex(lo(s.xg.clip(1e-5,1-1e-5))+s.niv)
    pos=pd.concat([pd.read_parquet(OUT/f'jm_{y}.parquet',columns=['pid','pos']) for y in ys]).drop_duplicates('pid',keep='last').set_index('pid').pos
    s['isD']=s.shooter.map(pos).eq('D'); n=s[s.en==0]
    pg=n.groupby(['shooter','isD','season','game'])[['goal','xg_cal']].sum().reset_index().sort_values('game')
    pg[['cg','cx']]=pg.groupby('shooter')[['goal','xg_cal']].cumsum()-pg[['goal','xg_cal']]
    ps=pg.groupby(['isD','season'])[['goal','xg_cal']].sum(); m=(ps.groupby(level=0).cumsum()-ps); m=((m.goal+300)/(m.xg_cal+300)).rename('m0').reset_index(); pg=pg.merge(m,on=['isD','season'])
    pg['mult']=(pg.cg+KT*pg.m0)/(pg.cx+KT); s=s.merge(pg[['shooter','game','mult']],on=['shooter','game'],how='left'); s['mult']=s.mult.fillna(1).where(s.en==0,1)
    s['xg_tal']=ex(lo(s.xg_cal)+np.log(s.mult)); return s
if __name__=='__main__':
    s=post(range(2012,int(sys.argv[1])+1)); s.to_parquet(OUT/'xg_final.parquet'); print(s.shape, s[['xg','xg_cal','xg_tal']].sum()/s.goal.sum())
