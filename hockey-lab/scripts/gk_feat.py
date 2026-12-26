# Statut et talent des gardiens partants, AVANT chaque match
import pandas as pd, numpy as np
L='/home/claude/lab/'
b=pd.read_pickle(L+'gm_base.pkl'); gg=pd.read_pickle(L+'gm_goalie.pkl'); gg['gameId']=gg.gameId.astype(int)
g=gg.groupby(['gameId','gid']).agg(gxg=('xGoals','sum'),gga=('goals','sum'),ice=('icetime','sum')).reset_index()
b=b.merge(g,on=['gameId','gid'],how='left').sort_values(['date','gameId']).reset_index(drop=True)
car={}; seas={}; gs={}; rows=[]
for r in b[['gameId','season','team','gid','gxg','gga','date']].itertuples(index=False):
    c=car.get(r.gid,0)
    st=seas.setdefault((r.season,r.team),{})
    top=max(st.values()) if st else 0; mine=st.get(r.gid,0); tot=sum(st.values())
    s=gs.get(r.gid,[0.,0.,0.,0.])  # gsax decroissant, n decroissant, gsax carriere, n carriere
    rows.append(dict(gameId=r.gameId,team=r.team,g_car=c,g_no1=int(mine>=top),g_share=mine/tot if tot else np.nan,
        g_ew=s[0],g_ewn=s[1],g_cs=s[2],g_cn=s[3]))
    car[r.gid]=c+1; st[r.gid]=mine+1
    if pd.notna(r.gxg):
        s=[s[0]*0.995+(r.gxg-r.gga),s[1]*0.995+1,s[2]+(r.gxg-r.gga),s[3]+1]; gs[r.gid]=s
f=pd.DataFrame(rows); f.to_pickle(L+'gk_feat.pkl')
# talent observe ensuite (match courant) selon statut connu avant : diagnostic descriptif sur 2015-2019 seulement
x=f.merge(b[['gameId','team','gxg','gga','season']],on=['gameId','team'])
x=x[(x.season>=2015)&(x.season<=2019)&x.gxg.notna()]; x['gsax']=x.gxg-x.gga
x['exp']=pd.cut(x.g_car,[-1,9,49,149,10**5],labels=['<10','10-49','50-149','150+'])
print('GSAx moyen par match (2015-2019) selon statut avant le match')
print(x.groupby(['exp','g_no1'],observed=True).gsax.agg(['mean','sem','size']).round(3).to_string())
