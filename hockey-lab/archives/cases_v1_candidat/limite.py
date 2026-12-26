"""La coupe des valeurs extremes a 4 ecarts types nuit-elle ? Mesure seulement. limite.py dev|conf"""
import sys; QUAND=sys.argv[1]; sys.argv=['x','dev']
from positif import *
YR=range(2016,2020) if QUAND=='dev' else range(2020,2026); rng=np.random.default_rng(6); print(QUAND)
def regle(L):
    for c in F: q=F0[c].groupby(g); F[c]=((F0[c]-q.transform('mean'))/q.transform('std')).clip(-L,L).fillna(0)
P={}
for L in (4,6,99):
    regle(L)
    for k in CASES: P[k,L]=pos(k,YR)
for k in CASES:
    y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&D.season.isin(YR)&(D.gp>=20); q={L:cw(P[k,L][ok].astype(float),y[ok],w[ok],D.isD[ok]) for L in (4,6,99)}
    co=lambda z,i=slice(None):(lambda p,t,w:(w*p*t).sum()/np.sqrt((w*p*p).sum()*(w*t*t).sum()))(z.p.values[i],z.y.values[i],z.w.values[i]); ids,inv=np.unique(D.pid[ok],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; d=np.array([[co(q[L],i)-co(q[4],i) for L in (6,99)] for i in (np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(200))])
    print(f'{k:11s} limite 4 {co(q[4]):.4f} | '+' | '.join(f'{n} {co(q[L]):.4f} [{np.percentile(d[:,j],2.5):+.4f};{np.percentile(d[:,j],97.5):+.4f}]' for j,(n,L) in enumerate((('limite 6',6),('aucune',99)))),flush=True)
