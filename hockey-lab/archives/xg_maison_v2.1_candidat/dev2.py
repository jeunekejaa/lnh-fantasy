import re
src=open('hockey-lab/hockey-lab/xg_v2/dev1.py',encoding='utf-8-sig').read(); import sys; sys.path.insert(0,'hockey-lab/hockey-lab/xg_v2')
exec(src.split("sets={")[0]); from paths import LAB
from sklearn.tree import export_text
n=tr[tr.en==0]; C=[c for c in f.FULL if c!='type']; X=n[C].astype('float32').fillna(-99); t=DecisionTreeClassifier(max_leaf_nodes=60,min_samples_leaf=60).fit(X,n.goal); l=t.apply(X); q=n.goal.groupby(l).mean().sort_values(ascending=False)
for leaf in q.index[:3]:
    z=n[l==leaf]; print(round(q[leaf],2),len(z)); print(z[['sk_for','sk_ag','type','k0','dt0','x0','X','Y','per','tstate','tfo']].describe(include='all').loc[['mean','top','freq','min','max'] if 'top' in z.describe(include='all').index else ['mean','min','max']].round(1).to_string()); print(z.type.value_counts().head(3).to_dict(), z.k0.value_counts().head(3).to_dict(), z.ev.value_counts().to_dict())
F=[c for c in f.FULL if c!='tstate']; p,_=fit(F); te=te.assign(p=p)
mp=pd.read_csv(LAB/'mp_shots/shots_2018.zip'); mp=mp[mp.isPlayoffGame==0]; h=mp.isHomeTeam==1
mp['game']=2018*1000000+mp.game_id; mp['pt']=np.where(h,mp.awayPenalty1TimeLeft,mp.homePenalty1TimeLeft); mp['shooter']=mp.shooterPlayerId; mp['t']=mp.time
k=['game','t','shooter','goal']; m=te.drop_duplicates(k,keep=False).merge(mp.drop_duplicates(k,keep=False)[k+['xGoal','pt','homePenalty1TimeLeft','awayPenalty1TimeLeft','xCordAdjusted','shotAngle','shotType','timeSinceLastEvent','lastEventCategory']],on=k); print('apparies',len(m)/len(te))
def cmp(z,n): d=f.ll(z.p,z.goal)-f.ll(z.xGoal,z.goal); g=d if isinstance(d,np.ndarray) else d.values; gg=pd.Series(g).groupby(z.game.values).sum(); print(f'{n:30s} n={len(z)} nous {f.ll(z.p,z.goal).mean():.5f} MP {f.ll(z.xGoal,z.goal).mean():.5f} ecart {g.mean():+.5f} ±{1.96*gg.std()*len(gg)**.5/len(z):.5f} AUC {roc_auc_score(z.goal,z.p):.4f}/{roc_auc_score(z.goal,z.xGoal):.4f} somme {z.p.sum()/z.goal.sum():.3f}/{z.xGoal.sum()/z.goal.sum():.3f}')
g=(m.en==0)&(m.own_en==0); ev=g&(m.sk_for==5)&(m.sk_ag==5)
cmp(m,'tout'); cmp(m[ev],'5c5'); cmp(m[ev&(m.homePenalty1TimeLeft==0)&(m.awayPenalty1TimeLeft==0)],'5c5 minuterie 0'); cmp(m[ev&~((m.homePenalty1TimeLeft==0)&(m.awayPenalty1TimeLeft==0))],'5c5 minuterie >0'); cmp(m[g&(m.adv>0)],'avantage num.'); cmp(m[g&(m.adv<0)],'desavantage'); cmp(m[g&(m.adv==0)&(m.sk_for<5)],'4c4/3c3'); cmp(m[m.en==1],'filet desert'); cmp(m[m.own_en==1],'gardien retire')
z=m[ev]; 
for c,lab in ((z.reb==1,'5c5 rebond'),(z.dt0==0,'5c5 dt0=0'),(z.dist<15,'5c5 <15 pi'),(z.dist.between(15,35),'15-35'),(z.dist>35,'>35')): cmp(z[c],lab)
print('X differe', (z.xCordAdjusted-z.X).abs().gt(1).mean(), 'dt differe',(z.timeSinceLastEvent.clip(upper=120)-z.dt0).abs().gt(0).mean())
