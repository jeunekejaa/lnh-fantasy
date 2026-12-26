"""Chasse aux fuites : gain de chaque variable, et anomalies but / non-but."""
import pandas as pd, numpy as np, lightgbm as lgb, re, sys
from concurrent.futures import ThreadPoolExecutor
from paths import LAB
src=open(__file__.replace('diag_fuite','diag_mp'),encoding='utf-8-sig').read().split("print('saison")[0].replace('range(2007,2020)','range(2014,2018)')
exec(src)
P.update(num_threads=2,learning_rate=.08); tr=d[d.season<2017]; te=d[d.season==2017]; Y=te.goal.values
def run(drop):
    f=[c for c in F if c not in drop]; m=lgb.train(P,lgb.Dataset(tr[f],tr.goal,free_raw_data=False),180); return drop,ll(m.predict(te[f]),Y),m,f
_,b,m,f=run([]); print('base',round(b,5),'MP',round(ll(te.xGoal.values,Y),5))
print(pd.Series(m.feature_importance('gain'),f).sort_values(ascending=False).head(14).round(0).to_string())
G=[['timeDifferenceSinceChange'],['averageRestDifference'],['defendingTeamAverageTimeOnIce','shootingTeamAverageTimeOnIce','averageRestDifference','timeDifferenceSinceChange'],['shooterTimeOnIce'],['defendingTeamForwardsOnIce','shootingTeamForwardsOnIce'],['homePenalty1TimeLeft','awayPenalty1TimeLeft'],['diff'],['sf','sa'],['shotOnEmptyNet'],['timeSinceFaceoff'],['time'],['playerPositionThatDidEvent'],['offWing'],
 ['defendingTeamAverageTimeOnIce','shootingTeamAverageTimeOnIce','averageRestDifference','timeDifferenceSinceChange','shooterTimeOnIce','defendingTeamForwardsOnIce','shootingTeamForwardsOnIce']]
with ThreadPoolExecutor(3) as ex:
    for dr,l,_,_ in ex.map(run,G): print(f'sans {dr}: {l-b:+.5f}')
n=te[te.shotOnEmptyNet==0]
print(n.groupby('goal')[['timeDifferenceSinceChange','averageRestDifference','defendingTeamAverageTimeOnIce','shootingTeamAverageTimeOnIce','shooterTimeOnIce','defendingTeamForwardsOnIce','shootingTeamForwardsOnIce','homePenalty1TimeLeft','awayPenalty1TimeLeft','diff','sf','sa']].mean().T.round(3).to_string())
for c in ('shootingTeamForwardsOnIce','defendingTeamForwardsOnIce'): print(n.groupby(c).goal.agg(['size','mean']).round(4).to_string())
