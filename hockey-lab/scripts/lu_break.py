import pandas as pd, numpy as np
L='/home/claude/lab/'
x=pd.read_pickle(L+'lu_pred.pkl'); b=pd.read_pickle(L+'gm_base.pkl')
# Regle gardien no 1 (documentee) : le partant a le plus de departs pour son equipe cette saison AVANT ce match (egalite = no 1; 1er match = no 1)
b=b.sort_values(['date','gameId']); b['k']=1
b['avant']=b.groupby(['season','team','gid']).k.cumsum()-1
mx={}; no1=[]
for r in b[['season','team','gid','avant']].itertuples(index=False):
    key=(r.season,r.team); best=mx.get(key,{}); top=max(best.values()) if best else 0
    no1.append(int(r.avant>=top)); best[r.gid]=r.avant+1; mx[key]=best
b['no1']=no1
x=x.merge(b[['gameId','team','no1']].rename(columns={'team':'home','no1':'g1_h'}),on=['gameId','home'],how='left')
x=x.merge(b[['gameId','team','no1']].rename(columns={'team':'away','no1':'g1_a'}),on=['gameId','away'],how='left')
P='P V2 honnete (tout)'; y=x.win.values
rng=np.random.default_rng(7)
def stats(t,unit='date',B=3000):
    yy=t.win.values; a=t[P].values; m=np.clip(t.p_mkt.values,1e-4,1-1e-4); a2=np.clip(a,1e-4,1-1e-4)
    db=(a-yy)**2-(m-yy)**2
    dl=-(yy*np.log(a2)+(1-yy)*np.log(1-a2))+(yy*np.log(m)+(1-yy)*np.log(1-m))
    u,inv=np.unique(t[unit].values,return_inverse=True); S=np.bincount(inv,db); N=np.bincount(inv)
    bs=[S[i].sum()/N[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(B))]
    lo,hi=np.percentile(bs,[2.5,97.5])
    return f"n={len(t):5d} | Brier V2 {np.mean((a-yy)**2):.4f} marche {np.mean((m-yy)**2):.4f} | ecart {db.mean():+.4f} [{lo:+.4f};{hi:+.4f}] | logloss ecart {dl.mean():+.4f} | gagnants V2 {((a>.5)==yy).mean():.3f} marche {((m>.5)==yy).mean():.3f}"
print('== Global (bootstrap par soiree)'); print(stats(x))
print('== Global (bootstrap par saison)'); print(stats(x,'season'))
print('== Par saison')
for s,t in x.groupby('season'): print(s,stats(t))
# favori selon le marche, vu du cote du favori
x['fav_dom']=x.p_mkt>=0.5
print('== Favori a domicile vs favori a l etranger')
for k,t in x.groupby('fav_dom'): print('favori domicile' if k else 'favori visiteur',stats(t))
x['pfav']=np.where(x.fav_dom,x.p_mkt,1-x.p_mkt)
x['tfav']=pd.cut(x.pfav,[.5,.55,.6,.65,1.0],include_lowest=True)
print('== Selon la force du favori (cotes)')
for k,t in x.groupby('tfav',observed=True): print(k,stats(t))
print('== Gardiens (regle: no1 = plus de departs pour l equipe cette saison avant le match)')
x['gcat']=np.select([(x.g1_h==1)&(x.g1_a==1),(x.g1_h==0)&(x.g1_a==0)],['deux no1','deux substituts'],'un substitut')
for k,t in x.groupby('gcat'): print(k,stats(t))
print('== Calibration par tranches (vue equipe a domicile)')
bins=[0,.35,.45,.5,.55,.6,.65,.7,1]
for nm,c in [('V2',P),('marche','p_mkt')]:
    g=x.groupby(pd.cut(x[c],bins),observed=True).agg(n=('win','size'),predit=(c,'mean'),reel=('win','mean'))
    g['se']=np.sqrt(g.reel*(1-g.reel)/g.n); g['IC95']=['[%.3f;%.3f]'%(r-1.96*s,r+1.96*s) for r,s in zip(g.reel,g.se)]
    print(nm); print(g.drop(columns='se').round(3).to_string())
print('== Calibration du marche par saison (pente, constante)')
from sklearn.linear_model import LogisticRegression
for s,t in x.groupby('season'):
    lg=np.log(t.p_mkt/(1-t.p_mkt)).values.reshape(-1,1); bsl=[]
    for _ in range(500):
        i=rng.integers(0,len(t),len(t)); mm=LogisticRegression(C=1e6).fit(lg[i],t.win.values[i]); bsl.append(mm.coef_[0][0])
    mm=LogisticRegression(C=1e6).fit(lg,t.win); print(s,'pente %.2f [%.2f;%.2f] constante %+.2f'%(mm.coef_[0][0],*np.percentile(bsl,[2.5,97.5]),mm.intercept_[0]))
# ===== Ecarts >= 5 points (seuil fixe avant analyse)
print('== Ecarts V2 - marche >= 5 points (proba domicile)')
x['gap']=x[P]-x.p_mkt; x['ag']=x.gap.abs()
print('matchs avec ecart >=5 pts:',(x.ag>=.05).sum(),'sur',len(x))
x['tr']=pd.cut(x.ag,[.05,.10,.15,1],right=False,labels=['5-10','10-15','15+'])
for k,t in x[x.ag>=.05].groupby('tr',observed=True): print(k,stats(t))
x['sens']=np.where(x.gap>0,'V2 plus haut sur domicile','V2 plus bas sur domicile')
for k,t in x[x.ag>=.05].groupby('sens'): print(k,stats(t))
print('tous >=5',stats(x[x.ag>=.05]))
print('<5',stats(x[x.ag<.05]))
x.to_pickle(L+'lu_break.pkl')
