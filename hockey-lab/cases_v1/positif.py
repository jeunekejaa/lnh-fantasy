"""Memes equations que cases.py, mais aucun poids ne peut aller dans le mauvais sens (moindres carres non negatifs + penalite ridge fixe).
positif.py dev (2016-2019) | conf (2020-2025). Utilise aussi par notes.py."""
import sys; MODE=sys.argv[1] if len(sys.argv)>1 else 'dev'; sys.argv=['cases.py','dev']
from cases import *; from scipy.optimize import nnls
SENS={k:{m:1. for m in v} for k,v in CASES.items()}                            # sens permis de chaque mesure par rapport a la cible
for m in ('bloque','recup_D'): SENS['defense'][m]=-1.                          # cible defense = chances accordees
for m in ('prise','min_prise','min_prise_O'): SENS['discipline'][m]=-1.
AL=30.
def pos(k,yrs,coef=False):
    y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(g).transform('mean'); s=np.array([SENS[k][m] for m in CASES[k]]); out=pd.Series(np.nan,D.index); K={}
    for d in (0,1):
        for se in yrs:
            a=ok&(D.season<se)&(D.isD==d); te=(D.season==se)&(D.isD==d); Z=F.loc[a,CASES[k]].values*s; r=np.sqrt(w[a]/w[a].mean()).values; Y=yc[a].values/yc[a].std(); mu=np.average(Z,axis=0,weights=r*r); my=np.average(Y,weights=r*r); p=Z.shape[1]
            b=nnls(np.r_[(Z-mu)*r[:,None],np.eye(p)*np.sqrt(AL)],np.r_[(Y-my)*r,np.zeros(p)])[0]; out[te]=F.loc[te,CASES[k]].values*s@b; K[d]=dict(zip(CASES[k],b*s))
    return (out,K) if coef else out
if __name__=='__main__':
    YR=range(2016,2020) if MODE=='dev' else range(2020,2026); rng=np.random.default_rng(6); print(f'{MODE} : correlation avec la meme habilete la saison suivante')
    for k in CASES:
        y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&D.season.isin(YR)&(D.gp>=20); P=dict(seule=SEULE[k],avant=appris(k,YR),positive=pos(k,YR)); q={a:cw(v[ok].astype(float),y[ok],w[ok],D.isD[ok]) for a,v in P.items()}
        co=lambda z,i=slice(None):(lambda p,t,w:(w*p*t).sum()/np.sqrt((w*p*p).sum()*(w*t*t).sum()))(z.p.values[i],z.y.values[i],z.w.values[i]); ids,inv=np.unique(D.pid[ok],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]
        B=np.array([[co(q[a],i) for a in q] for i in (np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(200))]); r={a:co(z) for a,z in q.items()}; ic=lambda v:f'{np.percentile(v,2.5):+.3f};{np.percentile(v,97.5):+.3f}'
        print(f'{k:11s}',' '.join(f'{a} {v:.3f}' for a,v in r.items()),f"| positive-avant {r['positive']-r['avant']:+.3f} [{ic(B[:,2]-B[:,1])}] | positive-seule {r['positive']-r['seule']:+.3f} [{ic(B[:,2]-B[:,0])}]",flush=True)
