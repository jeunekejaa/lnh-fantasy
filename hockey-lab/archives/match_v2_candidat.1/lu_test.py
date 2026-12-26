import pandas as pd, numpy as np, sys, json
from sklearn.linear_model import LogisticRegression
L='/home/claude/lab/'
d=pd.read_pickle(L+'gm_pred.pkl'); f=pd.read_pickle(L+'lu_feat.pkl')
fh=f.add_prefix('h_').rename(columns={'h_gameId':'gameId','h_team':'home'})
fa=f.add_prefix('v_').rename(columns={'v_gameId':'gameId','v_team':'away'})
d=d.merge(fh,on=['gameId','home']).merge(fa,on=['gameId','away'])
for p in ['a','e']:
    for k in ['xgd','cre','dfa']: d[f'{p}d_{k}']=d[f'h_{p}_{k}']-d[f'v_{p}_{k}']
V1=['d_xg','d_g','d_gsax','b2b_h','b2b_a','rest_d']
M={'V1':V1,
   'V2 attaque':V1+['ed_cre'],'V2 defense':V1+['ed_dfa'],'V2 impact xG':V1+['ed_xgd'],
   'V2 honnete (tout)':V1+['ed_cre','ed_dfa','ed_xgd'],
   'V3 plafond (tout)':V1+['ad_cre','ad_dfa','ad_xgd']}
for s in range(2020,2027):
    tr=d[(d.season<s)&(d.season>=2015)]; te=d[d.season==s]
    for n,c in M.items():
        d.loc[te.index,'P '+n]=LogisticRegression(C=10,max_iter=500).fit(tr[c],tr.win).predict_proba(te[c])[:,1]
x=d[(d.season>=2020)&d.p_mkt.notna()].copy(); y=x.win.values
def br(p): return np.mean((p-y)**2)
def ll(p): p=np.clip(p,1e-4,1-1e-4); return -np.mean(y*np.log(p)+(1-y)*np.log(1-p))
rng=np.random.default_rng(42); dates=x.date.values; ud,inv=np.unique(dates,return_inverse=True)
def ci(a,b):
    df=(a-y)**2-(b-y)**2; S=np.bincount(inv,df); N=np.bincount(inv)
    bs=[]; 
    for _ in range(3000):
        i=rng.integers(0,len(S),len(S)); bs.append(S[i].sum()/N[i].sum())
    return np.percentile(bs,[2.5,97.5]), np.mean(np.array(bs)<0)
print('matchs communs',len(x))
print(f"{'modele':22s} brier   logloss  gagnants | vs V1: ecart [IC95] P(meilleur) | vs marche: ecart")
for n in M:
    p=x['P '+n].values; (lo,hi),pb=ci(p,x['P V1'].values)
    print(f"{n:22s} {br(p):.4f}  {ll(p):.4f}  {((p>.5)==y).mean():.3f} | {br(p)-br(x['P V1'].values):+.5f} [{lo:+.5f},{hi:+.5f}] {pb:.2f} | {br(p)-br(x.p_mkt.values):+.5f}")
print(f"{'marche':22s} {br(x.p_mkt.values):.4f}  {ll(x.p_mkt.values):.4f}  {((x.p_mkt>.5)==y).mean():.3f}")
x.to_pickle(L+'lu_pred.pkl')
