# Version 11 h : gardien probable reconstruit avec l'info connue avant le match
import pandas as pd, numpy as np
from collections import deque
from sklearn.linear_model import LogisticRegression
L='/home/claude/lab/'
b=pd.read_pickle(L+'gm_base.pkl').sort_values(['date','gameId']).reset_index(drop=True)
b['dt']=pd.to_datetime(b.date)
gg=pd.read_pickle(L+'gm_goalie.pkl'); gg['gameId']=gg.gameId.astype(int)
gsx=gg.assign(v=gg.xGoals-gg.goals).set_index(['gameId','gid']).v.to_dict()
KG=30; G={}; hist={}; last_start={}; prev_starter={}; streak={}; rows=[]
def gval(g):
    s=G.get(g,[0,0]); return s[0]/(s[1]+KG)
for gid_,grp in b.groupby('gameId',sort=False):
    recs=grp.to_dict('records')
    for r in recs:
        team=r['team']; h=hist.setdefault(team,deque(maxlen=40))
        cnt=pd.Series(list(h)).value_counts() if h else pd.Series(dtype=float)
        cands=list(cnt.index[:2]); 
        ps=prev_starter.get(team)
        if ps is not None and ps not in cands: cands=(cands+[ps])[:2]
        for c in cands:
            ls=last_start.get(c)
            rows.append(dict(gameId=gid_,team=team,season=r['season'],cand=c,y=int(c==r['gid']),
                share=cnt.get(c,0)/max(len(h),1), prev=int(c==ps), b2b=r['b2b'], prev_b2b=int(c==ps)*r['b2b'],
                days=min((r['dt']-ls).days,10) if ls is not None else 10, streak=streak.get(team,(None,0))[1]*int(c==ps),
                gs=gval(c), gs_act=gval(r['gid']), act=r['gid']))
    for r in recs:
        team=r['team']; hist[team].append(r['gid']); last_start[r['gid']]=r['dt']
        st=streak.get(team,(None,0)); streak[team]=(r['gid'],st[1]+1 if st[0]==r['gid'] else 1)
        prev_starter[team]=r['gid']
        v=gsx.get((gid_,r['gid']))
        if v is not None:
            g=G.setdefault(r['gid'],[0,0]); g[0]=g[0]*0.995+v; g[1]=g[1]*0.995+1
c=pd.DataFrame(rows)
# modele du partant, entraine par saison sur les saisons precedentes
F=['share','prev','b2b','prev_b2b','days','streak']
c['p']=np.nan
for s in range(2012,2027):
    tr=c[(c.season<s)&(c.season>=2010)]; te=c[c.season==s]
    c.loc[te.index,'p']=LogisticRegression(C=10,max_iter=1000).fit(tr[F],tr.y).predict_proba(te[F])[:,1]
c['p']=c.p/c.groupby(['gameId','team']).p.transform('sum')
c.to_pickle(L+'gk11_cands.pkl')
t=c.dropna(subset=['p'])
top=t.sort_values('p').groupby(['gameId','team']).tail(1)
inc=t.groupby(['gameId','team']).y.max()
print('equipe-matchs',len(top),'| partant reel parmi les 2 candidats:',inc.mean().round(3),'| choix le plus probable = reel:',top.y.mean().round(3))
print('par saison (choix correct):',top.groupby('season').y.mean().round(3).to_dict())
tt=t[t.groupby(['gameId','team']).y.transform('max')==1]
print('Brier probas partant (quand le reel est candidat):',np.mean((tt.p-tt.y)**2).round(4))
print('verif gs_act vs d_gsax original sur quelques matchs (doit concorder):')
d=pd.read_pickle(L+'gm_pred.pkl').head(2000).tail(3)
for r in d.itertuples():
    a=c[(c.gameId==r.gameId)].drop_duplicates('team').set_index('team').gs_act
    print(round(r.d_gsax,5), round(a.get(r.home,np.nan)-a.get(r.away,np.nan),5))
