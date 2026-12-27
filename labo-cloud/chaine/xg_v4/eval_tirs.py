"""Exactitude tir par tir contre MoneyPuck. Usage : eval_tirs.py dev|conf"""
import sys, warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from paths import LAB, OUT; from post import post; from feat import ll
MODE=sys.argv[1]; T={'dev':[2018,2019],'conf':[2021,2022,2023,2024,2025],'live':[2026]}[MODE]
if MODE=='dev':
    for K in (15,30,60,120,240): q=post(range(2012,2020),KT=K); q=q[q.season.isin(T)]; print('talent K',K,round(ll(q.xg_tal,q.goal).mean(),5),'| sans talent',round(ll(q.xg_cal,q.goal).mean(),5),'| brut',round(ll(q.xg,q.goal).mean(),5))
    for K in (500,1500,5000): q=post(range(2012,2020),KN=K); q=q[q.season.isin(T)]; print('niveau K',K,round(ll(q.xg_cal,q.goal).mean(),5),'somme',round(q.xg_cal.sum()/q.goal.sum(),3))
s=post(range(2012,max(T)+1)); s=s[s.season.isin(T)]; M=[]
for y in T:
    m=pd.read_csv(LAB/f'mp_shots/shots_{y}.zip',usecols=['game_id','isPlayoffGame','time','shooterPlayerId','goal','xGoal']); m=m[m.isPlayoffGame==0]; M.append(pd.DataFrame(dict(game=y*1000000+m.game_id,t=m.time,shooter=m.shooterPlayerId.fillna(0).astype('int64'),goal=m.goal.astype(int),mp=m.xGoal)))
k=['game','t','shooter','goal']; m=s.drop_duplicates(k,keep=False).merge(pd.concat(M).drop_duplicates(k,keep=False),on=k); print(f'{MODE} {T} : {len(s)} tirs, apparies {len(m)/len(s):.1%}'); rng=np.random.default_rng(0)
def cmp(z,n,c='xg_cal'):
    d=ll(z[c],z.goal)-ll(z.mp,z.goal); u,i=np.unique(z.game.values,return_inverse=True); S,N=np.bincount(i,d),np.bincount(i); b=[S[j].sum()/N[j].sum() for j in (rng.integers(0,len(S),len(S)) for _ in range(500))]; l,h=np.percentile(b,[2.5,97.5])
    print(f'{n:34s} n={len(z):6d} nous {ll(z[c],z.goal).mean():.5f} MP {ll(z.mp,z.goal).mean():.5f} ecart {d.mean():+.5f} [{l:+.5f};{h:+.5f}] AUC {roc_auc_score(z.goal,z[c]):.4f}/{roc_auc_score(z.goal,z.mp):.4f} somme/buts {z[c].sum()/z.goal.sum():.3f}/{z.mp.sum()/z.goal.sum():.3f}')
g=(m.en==0)&(m.own_en==0); ev=g&(m.sk_for==5)&(m.sk_ag==5); av=(m.sk_for>m.sk_ag)&g
cmp(m[ev],'5c5 (test equitable)'); cmp(m[~av],'tout sauf avantage num.'); cmp(m[~av],'  idem, avec talent','xg_tal'); cmp(m[av],'avantage num. (MP contamine)'); cmp(m,'TOUT (MP contamine)')
for y in T: cmp(m[ev&(m.season==y)],f'  5c5 {y}')
z=m[ev]; print('calibration 5c5'); 
for c in ('xg_cal','mp'): t=z.groupby(pd.cut(z[c],[0,.02,.05,.1,.2,.3,1]),observed=True).agg(n=('goal','size'),predit=(c,'mean'),reel=('goal','mean')).round(3); print(c); print(t.to_string())
