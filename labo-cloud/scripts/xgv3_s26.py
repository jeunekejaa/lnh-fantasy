# xG v3 pour 2026-27 sur les tirs a jour (xg_maison/shots_2026.pkl, 600 matchs) : memes variables que le cache (xgv2_feat.py + ki_07_cache.py),
# modele w3 (2023-2025, poids egaux, geometrie v2 sans talent). Controle : variables et predictions identiques au cache sur les matchs communs.
import pandas as pd, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
L='/home/claude/lab/'; C=L+'kodo_idees/07_xg_3saisons/'; O=L+'xg_v3/'
s=pd.read_pickle(L+'xg_maison/shots_2026.pkl')
s['strength']=(s.sk_for.clip(3,6)-s.sk_ag.clip(3,6)).astype(int)
s['ptype']=s.ptype.fillna('aucun'); s['pzone']=s.pzone.fillna('?')
s['pdt']=s.pdt.clip(upper=120); s['pdist']=s.pdist.fillna(-1); s['diffc']=s['diff'].clip(-3,3)
g=s.groupby(['season','game','arena'],observed=True).agg(n=('dist','size'),sd=('dist','sum'),gl=('goal','sum')).reset_index().sort_values(['season','game'])
g['a_n']=g.groupby(['season','arena'],observed=True).n.cumsum()-g.n; g['a_sd']=g.groupby(['season','arena'],observed=True).sd.cumsum()-g.sd
g['l_n']=g.groupby('season').n.cumsum()-g.n; g['l_sd']=g.groupby('season').sd.cumsum()-g.sd; g['l_gl']=g.groupby('season').gl.cumsum()-g.gl
K=2000
g['arena_bias']=((g.a_sd+K*(g.l_sd/g.l_n.clip(lower=1)))/(g.a_n+K))-(g.l_sd/g.l_n.clip(lower=1)); g.loc[g.l_n<500,'arena_bias']=0
g['lg_rate']=(g.l_gl+20000*0.068)/(g.l_n+20000)
s=s.merge(g[['game','arena_bias','lg_rate']],on='game',how='left')
flip=(s.x!=s.xn)|((s.x==0)&(s.y!=s.yn))
s['pyn']=np.where(flip,-s.py,s.py); s['pxn']=np.where(s.pzone=='D_own',-s.px.abs(),s.px.abs())
ok=(s.pdt<=3)&(s.psame==1)
s['dy']=np.where(ok,(s.yn-s.pyn).abs(),-1)
s['cross']=(ok&(np.sign(s.yn)!=np.sign(s.pyn))&((s.yn-s.pyn).abs()>=15)&(s.pzone=='O')).astype(int)
a_now=np.degrees(np.arctan2(s.yn,89-s.xn)); a_prev=np.degrees(np.arctan2(s.pyn,89-s.pxn)); da=(a_now-a_prev).abs(); da=np.minimum(da,360-da)
s['dang2']=np.where(ok&(s.pzone=='O'),da,-1); s['ayn']=s.yn.abs(); s['lat_speed']=np.where(ok,(s.yn-s.pyn).abs()/s.pdt.clip(lower=1),-1)
CATS={'type':['backhand','bat','between-legs','cradle','deflected','inconnu','poke','slap','snap','tip-in','wrap-around','wrist'],
 'ptype':['aucun','blocked-shot','faceoff','giveaway','goal','hit','missed-shot','penalty','shot-on-goal','takeaway'],'pzone':['?','D_own','N','O'],
 'arena':['ANA','ARI','ATL','BOS','BUF','CAR','CBJ','CGY','CHI','COL','DAL','DET','EDM','FLA','LAK','MIN','MTL','NJD','NSH','NYI','NYR','OTT','PHI','PHX','PIT','SEA','SJS','STL','TBL','TOR','UTA','VAN','VGK','WPG','WSH']}
for c,cats in CATS.items():
    v=s[c].astype(str); assert v.isin(cats).all(), (c, v[~v.isin(cats)].unique()); s[c]=pd.Categorical(v,categories=cats).codes.astype('float32')
F=['dist','ang','behind','xn','yn','type','sk_for','sk_ag','strength','en','diffc','per','ot','home','pdt','ptype','psame','pzone','pdist','rebound','rush','px','py','dang','speed','tfo','gsec','handR','offwing','isD','arena','s_avg','s_max','s_min','d_avg','d_max','d_min','rest_diff','s_F','d_F','shooter_toi','arena_bias','lg_rate','pyn','pxn','dy','cross','dang2','ayn','lat_speed']
for c in F:
    if s[c].dtype==bool: s[c]=s[c].astype('int8')
    s[c]=pd.to_numeric(s[c],errors='coerce').astype('float32')
Kk=['game','per','t','shooter','x','y']
cache=pd.read_pickle(C+'shots_compact.pkl'); tr=cache[(cache.season>=2023)&(cache.season<=2025)]
old=cache[cache.season==2026]; m=old.merge(s[Kk+F],on=Kk,suffixes=('_c','_n')); m=m[~m.duplicated(Kk,keep=False)]
bad={c:int((~np.isclose(m[c+'_c'].fillna(-999),m[c+'_n'].fillna(-999),atol=1e-4)).sum()) for c in F}
print('controle variables (tirs communs',len(m),'/',len(old),') ecarts:',{k:v for k,v in bad.items() if v})
cat=[F.index(c) for c in CATS]
gb=HistGradientBoostingClassifier(max_iter=400,learning_rate=0.05,max_leaf_nodes=31,min_samples_leaf=200,categorical_features=cat,random_state=0)
gb.fit(tr[F].to_numpy(),tr.goal.to_numpy(),sample_weight=np.ones(len(tr)))
out=s[['game','season','per','t','home','shooter','goalie','goal','en','x','y']].copy(); out['xg']=gb.predict_proba(s[F].to_numpy())[:,1].astype('float32')
p=pd.read_pickle(C+'pred_geo_w3.pkl'); p=p[p.season==2026]; mm=p.merge(out,on=Kk); mm=mm[~mm.duplicated(Kk,keep=False)]
print('controle predictions vs pred_geo_w3 2026 : |d| moyen %.6f max %.6f'%((mm.p-mm.xg).abs().mean(),(mm.p-mm.xg).abs().max()))
out.to_pickle(O+'xg_by_season/2026.pkl'); print(2026,len(out),'matchs',out.game.nunique(),'xG/buts %.3f'%(out.xg.sum()/out.goal.sum()))
