import pandas as pd, numpy as np, sys
L='/home/claude/lab/'
m=pd.read_pickle(L+'lu_games.pkl')
DEC=float(sys.argv[1]) if len(sys.argv)>1 else 0.98; CAR=0.6; K=float(sys.argv[2]) if len(sys.argv)>2 else 3.0
m['toi']=m.icetime__all/3600.0
m['cre']=m.I_F_xGoals__all+0.7*m.I_F_primaryAssists__all+0.4*m.I_F_secondaryAssists__all
m['onF']=m.OnIce_F_xGoals__all; m['onA']=m.OnIce_A_xGoals__all
m['pptoi']=m.icetime__5on4/3600.0; m['ppc']=m.I_F_xGoals__5on4+0.7*m.I_F_primaryAssists__5on4
g=m.groupby('season')[['onF','onA','cre','toi']].sum(); 
MU_on=(g.onF.sum()/g.toi.sum()); MU_cre=g.cre.sum()/g.toi.sum()
print('moyennes /h', round(MU_on,3), round(MU_cre,3))
P={}  # pid -> [w, toi_ew, onF, onA, cre, tois, ppt, ppc, season, ngames_w]
def rate(pid):
    s=P.get(pid)
    if s is None: return dict(toi=0.25,on=0.0,cre=MU_cre*0.6,onA=MU_on,pp=0.0,known=0)
    w,te,oF,oA,cr,ts,ppt,ppc,_,=s[:9]
    return dict(toi=te/max(w,1e-9) if w>0 else 0.25, on=(oF-oA)/(ts+K), onA=(oA+K*MU_on)/(ts+K), cre=(cr+K*MU_cre*0.6)/(ts+K), pp=ppt/max(w,1e-9), known=1)
def lineup(pids):
    r=[rate(p) for p in pids]
    t=np.array([x['toi'] for x in r]); t=t/ t.sum()*5.0 if t.sum()>0 else t  # 5 patineurs sur la glace
    return dict(xgd=float(np.sum(t*np.array([x['on'] for x in r]))),
                cre=float(np.sum(t*np.array([x['cre'] for x in r]))),
                dfa=float(np.sum(t*np.array([x['onA'] for x in r]))),
                unk=float(np.mean([1-x['known'] for x in r])))
last={}; rows=[]
cols=['pid','toi','onF','onA','cre','pptoi','ppc','season']
for (gid,team),grp in m.groupby(['gameId','team'],sort=False):
    pids=grp.pid.tolist(); season=grp.season.iloc[0]
    # report de saison
    for p in pids:
        s=P.get(p)
        if s is not None and s[8]!=season:
            for i in range(8): s[i]*=CAR
            s[8]=season
    act=lineup(pids)
    prev=last.get(team)
    exp=lineup(prev) if prev else act
    rows.append(dict(gameId=gid,team=team,season=season,**{'a_'+k:v for k,v in act.items()},**{'e_'+k:v for k,v in exp.items()},
                     chg=len(set(pids)-set(prev or pids))))
    for r in grp[cols].itertuples(index=False):
        s=P.setdefault(r.pid,[0,0,0,0,0,0,0,0,season])
        for i in range(8): s[i]*=DEC
        s[0]+=1; s[1]+=r.toi; s[2]+=r.onF; s[3]+=r.onA; s[4]+=r.cre; s[5]+=r.toi; s[6]+=r.pptoi; s[7]+=r.ppc
    last[team]=pids
f=pd.DataFrame(rows); f.to_pickle(L+'lu_feat.pkl'); print(f.describe().round(3).T[['mean','std']].to_string())
