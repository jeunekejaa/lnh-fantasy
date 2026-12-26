import pandas as pd,numpy as np,sys
from sklearn.linear_model import LogisticRegression
d=pd.read_pickle(sys.argv[1] if len(sys.argv)>1 else 'lab/gm_pred.pkl'); col=sys.argv[2] if len(sys.argv)>2 else 'p_complet'
x=d[(d.season>=2020)&d.p_mkt.notna()].copy(); y=x.win.values
x['diff']=(x[col]-y)**2-(x.p_mkt-y)**2
print('matchs',len(x),'| erreur nous',round(((x[col]-y)**2).mean(),4),'marche',round(((x.p_mkt-y)**2).mean(),4),'| ecart',round(x['diff'].mean(),5))
rng=np.random.default_rng(42)
for unit in ['date','season']:
    g=x.groupby(unit)['diff'].agg(['sum','count']); S=g['sum'].values; N=g['count'].values
    b=[]
    for _ in range(5000):
        i=rng.integers(0,len(g),len(g)); b.append(S[i].sum()/N[i].sum())
    lo,hi=np.percentile(b,[2.5,97.5]); print(f'bootstrap par {unit} ({len(g)} blocs): IC95 ecart [{lo:+.5f}, {hi:+.5f}]  P(nous meilleurs)={np.mean(np.array(b)<0):.2f}')
def calib(p):
    lg=np.log(np.clip(p,1e-4,1-1e-4)/(1-np.clip(p,1e-4,1-1e-4))).reshape(-1,1)
    m=LogisticRegression(C=1e6).fit(lg,y); return m.coef_[0][0], m.intercept_[0]
for nm,c in [('nous',col),('marche','p_mkt')]:
    s,i=calib(x[c].values); print(f'calibration {nm}: pente {s:.3f} (ideal 1), intercept {i:+.3f} (ideal 0)')
x['bin']=pd.cut(x[col],[0,.35,.45,.5,.55,.6,.65,.7,1])
print(x.groupby('bin',observed=True).agg(n=('win','size'),predit=(col,'mean'),reel=('win','mean')).round(3).to_string())
print(x.groupby('season').apply(lambda t: pd.Series({'n':len(t),'nous':((t[col]-t.win)**2).mean(),'marche':((t.p_mkt-t.win)**2).mean()})).round(4).to_string())
