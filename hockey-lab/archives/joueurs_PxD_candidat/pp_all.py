import pandas as pd, numpy as np, sys
from sklearn.ensemble import HistGradientBoostingRegressor
L='/home/claude/lab/'; MODE=sys.argv[1] if len(sys.argv)>1 else 'dev'
d=pd.read_pickle(L+'pp_data.pkl').copy()
C=['G','A','A1','A2','ixg','sog','toi','pp','onF','onGF']
F=[p+k+'_pg' for p in ['c_','p_','q_','l_'] for k in C]+['c_gp','p_gp','q_gp','mois']
tests=[2016,2017,2018] if MODE=='dev' else [2021,2022,2023,2024,2025]
K=float(sys.argv[2]) if len(sys.argv)>2 else 30
for y in ['G','A']:
    d['B0_'+y]=d['c_'+y+'_pg']
    num=d['c_'+y]+0.6*d['p_'+y].fillna(0)+0.3*d['q_'+y].fillna(0); den=d.c_gp+0.6*d.p_gp.fillna(0)+0.3*d.q_gp.fillna(0)
    mu=d.groupby('season')['c_'+y].transform('sum')/d.groupby('season').c_gp.transform('sum')
    d['B1_'+y]=(num+K*mu)/(den+K)
    d['M_'+y]=np.nan
for s in tests:
    tr=d[(d.season<s)&(d.season!=2019)&d.y_n.notna()]; te=d[d.season==s]
    for y in ['G','A']:
        mdl=HistGradientBoostingRegressor(loss='poisson',max_iter=300,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=40,random_state=0)
        mdl.fit(tr[F],tr['y_'+y]/tr.y_n,sample_weight=tr.y_n)
        d.loc[te.index,'M_'+y]=mdl.predict(te[F])
d[d.season.isin(tests)].to_pickle(L+f'pp_all_{MODE}.pkl')
