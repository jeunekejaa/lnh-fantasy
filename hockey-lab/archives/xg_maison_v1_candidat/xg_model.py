import pandas as pd, numpy as np, zipfile, sys
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
L='/home/claude/lab/'; MODE=sys.argv[1] if len(sys.argv)>1 else 'dev'
s=pd.read_pickle(L+'xg_shots.pkl')
s['strength']=(s.sk_for.clip(3,6)-s.sk_ag.clip(3,6)).astype(int)
s['ptype']=s.ptype.fillna('aucun'); s['pzone']=s.pzone.fillna('?')
s['pdt']=s.pdt.clip(upper=120); s['pdist']=s.pdist.fillna(-1)
s['diffc']=s['diff'].clip(-3,3)
# biais d'arena et niveau de la ligue, estimes SANS fuite : matchs deja joues cette saison (avant le match du tir)
g=s.groupby(['season','game','arena'],observed=True).agg(n=('dist','size'),sd=('dist','sum'),gl=('goal','sum')).reset_index().sort_values(['season','game'])
g['a_n']=g.groupby(['season','arena'],observed=True).n.cumsum()-g.n; g['a_sd']=g.groupby(['season','arena'],observed=True).sd.cumsum()-g.sd
g['l_n']=g.groupby('season').n.cumsum()-g.n; g['l_sd']=g.groupby('season').sd.cumsum()-g.sd; g['l_gl']=g.groupby('season').gl.cumsum()-g.gl
K=2000
g['arena_bias']=((g.a_sd+K*(g.l_sd/g.l_n.clip(lower=1)))/(g.a_n+K))-(g.l_sd/g.l_n.clip(lower=1)); g.loc[g.l_n<500,'arena_bias']=0
g['lg_rate']=(g.l_gl+20000*0.068)/(g.l_n+20000)
s=s.merge(g[['game','arena_bias','lg_rate']],on='game',how='left')
CAT=['type','ptype','pzone','arena']
s['arena']=s.arena.astype(str)
for c in CAT: s[c]=s[c].astype('category')
F=['dist','ang','behind','xn','yn','type','sk_for','sk_ag','strength','en','diffc','per','ot','home','pdt','ptype','psame','pzone','pdist','rebound','rush','px','py','dang','speed','tfo','gsec','handR','offwing','isD','arena','s_avg','s_max','s_min','d_avg','d_max','d_min','rest_diff','s_F','d_F','shooter_toi','arena_bias','lg_rate']
TESTS=[2017,2018] if MODE=='dev' else [2021,2022,2023,2024,2025]
parts=[]
for ys in TESTS:
    tr=s[(s.season<ys)&(s.season!=2019 if ys>2020 else True)] if False else s[s.season<ys]
    gb=HistGradientBoostingClassifier(max_iter=400,learning_rate=0.05,max_leaf_nodes=31,min_samples_leaf=200,categorical_features=[F.index(c) for c in CAT],random_state=0)
    gb.fit(tr[F],tr.goal,sample_weight=0.9**(tr.season.max()-tr.season))
    t_=s[s.season==ys]; parts.append(t_.assign(p_gb=gb.predict_proba(t_[F])[:,1]))
te=pd.concat(parts); tr=s[s.season<TESTS[0]]
# reference simple : distance + angle + type (logistique)
Xl=lambda d: pd.get_dummies(d[['type']].astype(str)).reindex(columns=sorted(pd.get_dummies(tr[['type']].astype(str)).columns),fill_value=0).assign(dist=d.dist,ang=d.ang,d2=d.dist**2/100,en=d.en,reb=d.rebound)
lr=LogisticRegression(max_iter=2000).fit(Xl(tr),tr.goal); te=te.assign(p_lr=lr.predict_proba(Xl(te))[:,1])
# MoneyPuck, memes tirs
mp=[]
for y in sorted(te.season.unique()):
    try: z=zipfile.ZipFile(L+f'mp_shots/shots_{y}.zip'); d=pd.read_csv(z.open(z.namelist()[0]),usecols=['season','game_id','period','time','shooterPlayerId','event','xGoal','isPlayoffGame'])
    except Exception as e: print('MP',y,e); continue
    d=d[(d.isPlayoffGame==0)&d.event.isin(['SHOT','MISS','GOAL'])]; d['game']=(d.season*1000000+d.game_id).astype(int)
    mp.append(d[['game','period','time','shooterPlayerId','xGoal']])
mp=pd.concat(mp); mp['k']=1
te['tt']=te.t
m=te.merge(mp.rename(columns={'period':'per','time':'tt','shooterPlayerId':'shooter'}),on=['game','per','tt','shooter'],how='left')
m=m[~m.duplicated(['game','per','tt','shooter','x','y'],keep=False)|m.xGoal.isna()]
both=m[m.xGoal.notna()]
def ll(p,y): p=np.clip(p,1e-6,1-1e-6); return -(y*np.log(p)+(1-y)*np.log(1-p))
print(f'== {MODE} : entrainement {len(tr)} tirs, test {len(te)} tirs ; apparies a MoneyPuck {len(both)} ({len(both)/len(te):.1%})')
y=both.goal.values; rng=np.random.default_rng(0); g,inv=np.unique(both.game.values,return_inverse=True)
def ci(v):
    S=np.bincount(inv,v); N=np.bincount(inv); b=[S[i].sum()/N[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(500))]; return np.percentile(b,[2.5,97.5])
for nm,c in [('nous (arbres)','p_gb'),('nous (simple)','p_lr'),('MoneyPuck','xGoal')]:
    p=both[c].values; d=ll(p,y)-ll(both.xGoal.values,y); lo,hi=ci(d)
    print(f'  {nm:15s} logloss {ll(p,y).mean():.5f}  Brier {np.mean((p-y)**2):.5f}  AUC {roc_auc_score(y,p):.4f}  somme xG/buts {p.sum()/y.sum():.3f} | vs MP {d.mean():+.5f} [{lo:+.5f};{hi:+.5f}]')
for nm,c in [('nous (arbres)','p_gb'),('MoneyPuck','xGoal')]:
    t=both.groupby(pd.cut(both[c],[0,.02,.05,.1,.2,.3,.5,1]),observed=True).agg(n=('goal','size'),predit=(c,'mean'),reel=('goal','mean'))
    print('  calibration',nm); print('  '+t.round(4).to_string().replace('\n','\n  '))
both.to_pickle(L+f'xg_pred_{MODE}.pkl')
import pickle; pickle.dump(gb,open(L+f'xg_gb_{MODE}.pkl','wb'))
