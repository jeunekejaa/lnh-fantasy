import pandas as pd, numpy as np, sys
L='/home/claude/lab/'; MODE=sys.argv[1]; ALPHAS=[float(a) for a in sys.argv[2].split(',')]
x=pd.read_pickle(L+f'pp_pred_{MODE}.pkl'); n=x.y_n.values; lg=x.M_G.values; la=x.M_A.values
yG=x.y_G.values; yA=x.y_A.values; yP=yG+yA
rng=np.random.default_rng(9); R=4000
for a in ALPHAS:
    cov={}; wid={}
    m=rng.gamma(a,1/a,(R,len(x))) if a<1e6 else np.ones((R,len(x)))
    G=rng.poisson(n*lg*m); A=rng.poisson(n*la*m); P=G+A
    for nm,S,y in [('buts',G,yG),('passes',A,yA),('points',P,yP)]:
        for lv in [0.5,0.8,0.95]:
            lo=np.quantile(S,(1-lv)/2,axis=0,method='lower'); hi=np.quantile(S,1-(1-lv)/2,axis=0,method='higher')
            cov[(nm,lv)]=((y>=lo)&(y<=hi)).mean(); wid[(nm,lv)]=(hi-lo).mean()
    err=np.mean([abs(cov[k]-k[1]) for k in cov])
    print(f'alpha {a:>8}: ecart moyen de couverture {err:.4f} | '+' | '.join(f"{nm} " + "/".join(f"{cov[(nm,lv)]:.2f}" for lv in [0.5,0.8,0.95]) + " larg " + "/".join(f"{wid[(nm,lv)]:.1f}" for lv in [0.5,0.8,0.95]) for nm in ['buts','passes','points']))
