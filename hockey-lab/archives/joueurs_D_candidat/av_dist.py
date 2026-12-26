import pandas as pd, numpy as np, sys
from scipy.stats import betabinom
L='/home/claude/lab/'; MODE=sys.argv[1]; COL=sys.argv[2]; RHOS=[float(r) for r in sys.argv[3].split(',')]
x=pd.read_pickle(L+f'av_pred_{MODE}.pkl'); p=x[COL].values; R=x.R.values; y=x.y.values
for rho in RHOS:
    s=(1-rho)/rho; a=p*s; b=(1-p)*s; cov={}; wid={}
    for lv in [0.5,0.8,0.95]:
        lo=betabinom.ppf((1-lv)/2,R,a,b); hi=betabinom.ppf(1-(1-lv)/2,R,a,b)
        cov[lv]=((y>=lo)&(y<=hi)).mean(); wid[lv]=(hi-lo).mean()
    err=np.mean([abs(cov[k]-k) for k in cov])
    print(f'rho {rho:.3f}: ecart couverture {err:.4f} | couverture '+'/'.join(f'{cov[k]:.3f}' for k in cov)+' | largeur '+'/'.join(f'{wid[k]:.1f}' for k in wid))
