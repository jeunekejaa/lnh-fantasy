"""Meme fuite dans l'xG des joueurs de MoneyPuck, saison par saison (5 contre 4, filet garde)."""
import numpy as np, pandas as pd; from paths import LAB
print('saison  tirs minuterie=0  taux de but  xG_MP | minuterie>0 taux  xG_MP | part des buts en 5c4 touches')
for y in range(2018,2027):
    d=pd.read_csv(LAB/f'mp_shots/shots_{y}.zip',usecols=['isHomeTeam','homeSkatersOnIce','awaySkatersOnIce','homePenalty1TimeLeft','awayPenalty1TimeLeft','goal','xGoal','shotOnEmptyNet','isPlayoffGame']); d=d[d.isPlayoffGame==0]; h=d.isHomeTeam==1
    sf=np.where(h,d.homeSkatersOnIce,d.awaySkatersOnIce); sa=np.where(h,d.awaySkatersOnIce,d.homeSkatersOnIce); pt=np.where(h,d.awayPenalty1TimeLeft,d.homePenalty1TimeLeft); q=(sf==5)&(sa==4)&(d.shotOnEmptyNet==0); a,b=d[q&(pt==0)],d[q&(pt>0)]
    print(y,f'{len(a):6d} {a.goal.mean():.3f} {a.xGoal.mean():.3f} | {len(b)} {b.goal.mean():.3f} {b.xGoal.mean():.3f} | {a.goal.sum()/d[q].goal.sum():.1%}')
