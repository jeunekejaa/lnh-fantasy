import pandas as pd, numpy as np, sys
r=pd.read_pickle('/home/claude/lab/sim/sim_%s.pkl'%(sys.argv[1] if len(sys.argv)>1 else '10000'))
r['mois']=pd.to_datetime(r.start).dt.month
def ll(p,y): p=np.clip(p,1e-4,1-1e-4); return -(y*np.log(p)+(1-y)*np.log(1-p))
rng=np.random.default_rng(1)
def boot(v,g):  # bootstrap par saison
    u,inv=np.unique(g,return_inverse=True); S=np.bincount(inv,v); N=np.bincount(inv)
    b=[S[i].sum()/N[i].sum() for i in (rng.integers(0,len(S),len(S)) for _ in range(2000))]; return np.percentile(b,[2.5,97.5])
print('== Points finaux : erreur moyenne (MAE) et ecart-type predit, par date de depart')
g=r.assign(e=(r.pts_pred-r.pts_act).abs(),z=(r.pts_act-r.pts_pred)/r.pts_sd.clip(lower=0.5))
print(g.groupby('mois',sort=False).agg(matchs_restants=('rem','mean'),MAE=('e','mean'),sd_predit=('pts_sd','mean'),couverture80=('z',lambda z:(z.abs()<1.2816).mean()),couverture95=('z',lambda z:(z.abs()<1.96).mean())).round(3).to_string())
print('== Rang de conference : |rang predit - rang reel| moyen')
# rang predit par points attendus vs reel (dans la ligue)
r['rk_p']=r.groupby(['season','start']).pts_pred.rank(ascending=False); r['rk_a']=r.groupby(['season','start']).pts_act.rank(ascending=False)
print(r.assign(e=(r.rk_p-r.rk_a).abs()).groupby('mois',sort=False).e.mean().round(2).to_dict())
for nm,p,a in [('Qualification','pq','aq'),('Atteindre 2e ronde','pr2','ar2'),('Finale de conference','pr3','ar3'),('Finale','pr4','ar4'),('Coupe','pcup','acup')]:
    base=r.groupby(['season','start'])[a].transform('mean')
    print(f'== {nm} : Brier, logloss, reference (taux de base) par date')
    t=r.assign(b=(r[p]-r[a])**2,l=ll(r[p],r[a]),b0=(base-r[a])**2,l0=ll(base,r[a]))
    print(t.groupby('mois',sort=False)[['b','b0','l','l0']].mean().round(4).rename(columns={'b':'Brier','b0':'Brier base','l':'logloss','l0':'logloss base'}).to_string())
    sk=1-t.b.sum()/t.b0.sum(); lo,hi=boot((t.b0-t.b).values,t.season.values)
    print(f'   global : Brier {t.b.mean():.4f} vs base {t.b0.mean():.4f} | gain {t.b0.mean()-t.b.mean():+.4f} IC95 [{lo:+.4f};{hi:+.4f}] (bootstrap par saison)')
    bins=[0,.05,.1,.2,.3,.4,.5,.6,.7,.8,.9,.95,1.0001] if nm=='Qualification' else [0,.02,.05,.1,.2,.3,.5,1.0001]
    c=t.groupby(pd.cut(t[p],bins,right=False),observed=True).agg(n=(a,'size'),predit=(p,'mean'),reel=(a,'mean'))
    c['IC95']=['[%.2f;%.2f]'%(max(0,x-1.96*np.sqrt(x*(1-x)/n)),min(1,x+1.96*np.sqrt(x*(1-x)/n))) for x,n in zip(c.reel,c.n)]
    print('   calibration :'); print(c.round(3).to_string())
