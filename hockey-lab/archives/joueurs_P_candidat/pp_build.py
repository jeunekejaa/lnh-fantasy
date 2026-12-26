# Jeu de donnees joueur x date de prevision : etat AVANT la date, production APRES (par match joue)
import pandas as pd, numpy as np
L='/home/claude/lab/'
m=pd.read_pickle(L+'mp_games.pkl'); m['gameId']=m.gameId.astype(int)
dt=pd.read_pickle(L+'gm_base.pkl').groupby('gameId').date.first(); m['dt']=pd.to_datetime(m.gameId.map(dt))
m=m[m.dt.notna()&(m.gameId.astype(str).str[4:6]=='02')]
m=m.assign(G=m.I_F_goals__all,A1=m.I_F_primaryAssists__all,A2=m.I_F_secondaryAssists__all,ixg=m.I_F_xGoals__all,
           sog=m.I_F_shotsOnGoal__all,toi=m.icetime__all/60,pp=m.icetime__5on4/60,onF=m.OnIce_F_xGoals__all,onGF=m.OnIce_F_goals__all)
m['A']=m.A1+m.A2
C=['G','A','A1','A2','ixg','sog','toi','pp','onF','onGF']
rows=[]
for s in range(2013,2026):
    ms=m[m.season==s]; prev=m[m.season==s-1].groupby('pid')[C].sum().assign(gp=m[m.season==s-1].groupby('pid').size())
    prev2=m[m.season==s-2].groupby('pid')[C].sum().assign(gp=m[m.season==s-2].groupby('pid').size())
    for (yo,mo) in [(0,11),(0,12),(1,1),(1,2),(1,3)]:
        T=pd.Timestamp(s+yo,mo,1); bef=ms[ms.dt<T]; aft=ms[ms.dt>=T]
        if len(aft)==0: continue
        b=bef.groupby('pid')[C].sum().assign(gp=bef.groupby('pid').size()); b=b[b.gp>=5]
        last10=bef.sort_values('dt').groupby('pid').tail(10).groupby('pid')[C].sum()
        a=aft.groupby('pid')[['G','A']].sum().assign(n=aft.groupby('pid').size())
        tg=aft.groupby('pid').size()
        x=b.add_prefix('c_').join(prev.add_prefix('p_')).join(prev2.add_prefix('q_')).join(last10.add_prefix('l_')).join(a.add_prefix('y_'))
        x['season']=s; x['T']=T; x['mois']=mo
        # matchs restants de l'equipe (pour le modele D plus tard)
        rows.append(x.reset_index())
d=pd.concat(rows,ignore_index=True)
for p in ['c_','p_','q_']:
    g=d[p+'gp'].fillna(0)
    for k in C: d[p+k+'_pg']=d[p+k].fillna(0)/g.replace(0,np.nan)
for k in C: d['l_'+k+'_pg']=d['l_'+k]/10
d.to_pickle(L+'pp_data.pkl')
print(d.groupby('season').size().to_dict()); print('avec matchs apres T:',d.y_n.notna().mean().round(3))
