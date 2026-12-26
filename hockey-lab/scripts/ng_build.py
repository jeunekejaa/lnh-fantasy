# Prochain match : etat pre-match par joueur-match (sans fuite) + contexte du match
import pandas as pd, numpy as np
L='/home/claude/lab/'
m=pd.read_pickle(L+'lu_games.pkl')
m=m[m.gameId.astype(str).str[4:6]=='02'].copy(); m['dt']=pd.to_datetime(m.date)
m['G']=m.I_F_goals__all; m['A']=m.I_F_primaryAssists__all+m.I_F_secondaryAssists__all; m['A1']=m.I_F_primaryAssists__all
m['ixg']=m.I_F_xGoals__all; m['sog']=m.I_F_shotsOnGoal__all; m['toi']=m.icetime__all/60; m['pp']=m.icetime__5on4/60; m['onF']=m.OnIce_F_xGoals__all
m=m.sort_values(['pid','dt','gameId']).reset_index(drop=True)
C=['G','A','A1','ixg','sog','toi','pp','onF']
g=m.groupby('pid')
for h in (10,40):
    e=g[C].transform(lambda s: s.shift().ewm(halflife=h,min_periods=1).mean())
    for c in C: m[f'e{h}_{c}']=e[c]
gs=m.groupby(['pid','season'])
cs=gs[C].transform(lambda s: s.shift().fillna(0).cumsum()); n=gs.cumcount()
for c in C: m['s_'+c]=cs[c]/n.replace(0,np.nan)
m['s_n']=n; m['n_car']=g.cumcount()
# contexte du match : forces d'equipe pre-match (gm_pred), domicile, b2b
d=pd.read_pickle(L+'gm_pred.pkl')
H=pd.DataFrame({'gameId':d.gameId,'team':d.home,'home':1,'t_x':d.hx,'t_g':d.hg,'o_xa':d.axa,'o_ga':d.aga,'o_gs':d.ags,'b2b':d.b2b_h})
A=pd.DataFrame({'gameId':d.gameId,'team':d.away,'home':0,'t_x':d.ax,'t_g':d.ag,'o_xa':d.hxa,'o_ga':d.hga,'o_gs':d.hgs,'b2b':d.b2b_a})
m=m.merge(pd.concat([H,A]),on=['gameId','team'],how='inner')
keep=['pid','gameId','season','dt','team','G','A','n_car','s_n','home','t_x','t_g','o_xa','o_ga','o_gs','b2b']+[c for c in m.columns if c.startswith(('e10_','e40_','s_'))]
m=m[keep]; m=m[m.n_car>=5]
m.to_pickle(L+'ng_data.pkl'); print(m.shape, m.groupby('season').size().to_dict())
