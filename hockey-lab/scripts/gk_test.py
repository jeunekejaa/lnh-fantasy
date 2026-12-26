import pandas as pd, numpy as np, sys
from sklearn.linear_model import LogisticRegression
L='/home/claude/lab/'
MODE=sys.argv[1] if len(sys.argv)>1 else 'dev'
d=pd.read_pickle(L+'gm_pred.pkl'); f=pd.read_pickle(L+'lu_feat.pkl'); k=pd.read_pickle(L+'gk_feat.pkl')
fh=f.add_prefix('h_').rename(columns={'h_gameId':'gameId','h_team':'home'}); fa=f.add_prefix('v_').rename(columns={'v_gameId':'gameId','v_team':'away'})
d=d.merge(fh,on=['gameId','home']).merge(fa,on=['gameId','away'])
for kk in ['xgd','cre','dfa']: d['ed_'+kk]=d['h_e_'+kk]-d['v_e_'+kk]
kh=k.add_prefix('H').rename(columns={'HgameId':'gameId','Hteam':'home'}); ka=k.add_prefix('A').rename(columns={'AgameId':'gameId','Ateam':'away'})
d=d.merge(kh,on=['gameId','home']).merge(ka,on=['gameId','away'])
for K in (60,120):
    d[f'd_gsax_ew{K}']=d.Hg_ew/(d.Hg_ewn+K)-d.Ag_ew/(d.Ag_ewn+K)
    d[f'd_gsax_car{K}']=d.Hg_cs/(d.Hg_cn+K)-d.Ag_cs/(d.Ag_cn+K)
d['d_logcar']=np.log1p(d.Hg_car)-np.log1p(d.Ag_car)
d['d_no1']=d.Hg_no1-d.Ag_no1
d['d_rookie']=(d.Hg_car<10).astype(int)-(d.Ag_car<10).astype(int)
V2=['d_xg','d_g','d_gsax','b2b_h','b2b_a','rest_d','ed_cre','ed_dfa','ed_xgd']
M={'V2.1':V2,
 '+ statut no1/substitut':V2+['d_no1'],
 '+ experience (log departs)':V2+['d_logcar'],
 '+ recrue (<10 departs)':V2+['d_rookie'],
 'GSAx k=60 (remplace)':[c for c in V2 if c!='d_gsax']+['d_gsax_ew60'],
 'GSAx k=120 (remplace)':[c for c in V2 if c!='d_gsax']+['d_gsax_ew120'],
 'GSAx carriere k=120 (remplace)':[c for c in V2 if c!='d_gsax']+['d_gsax_car120'],
}
tests=range(2016,2020) if MODE=='dev' else range(2020,2027)
for s in tests:
    tr=d[(d.season<s)&(d.season>=2015)]; te=d[d.season==s]
    for n,c in M.items(): d.loc[te.index,'P '+n]=LogisticRegression(C=10,max_iter=1000).fit(tr[c],tr.win).predict_proba(te[c])[:,1]
x=d[d.season.isin(list(tests))].copy()
if MODE!='dev': x=x[x.p_mkt.notna()]
y=x.win.values; rng=np.random.default_rng(3); u,inv=np.unique(x.date.values,return_inverse=True)
x['sub']=np.where((x.Hg_no1==1)&(x.Ag_no1==1),'deux no1','au moins un substitut')
def row(p,ref,mask=None):
    m=np.ones(len(y),bool) if mask is None else mask
    db=((p-y)**2-(ref-y)**2)*m; S=np.bincount(inv,db); N=np.bincount(inv,m.astype(float))
    bs=[S[i].sum()/max(N[i].sum(),1) for i in (rng.integers(0,len(S),len(S)) for _ in range(2000))]
    return db.sum()/m.sum(), *np.percentile(bs,[2.5,97.5])
print('mode',MODE,'matchs',len(x))
for n in M:
    p=x['P '+n].values; a=row(p,x['P V2.1'].values); s1=row(p,x['P V2.1'].values,(x['sub']!='deux no1').values)
    line=f"{n:32s} Brier {np.mean((p-y)**2):.4f} | vs V2.1 {a[0]:+.5f} [{a[1]:+.5f};{a[2]:+.5f}] | matchs avec substitut {s1[0]:+.5f} [{s1[1]:+.5f};{s1[2]:+.5f}]"
    if MODE!='dev': m_=row(p,x.p_mkt.values); line+=f" | vs marche {m_[0]:+.5f} [{m_[1]:+.5f};{m_[2]:+.5f}]"
    print(line)
print('matchs avec substitut:',(x['sub']!='deux no1').sum())
