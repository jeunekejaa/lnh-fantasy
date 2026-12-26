"""Lecture unique : v1 inchangee contre MoneyPuck, 2020-2025 -> saison suivante."""
import sys,pathlib; sys.path.append(str(pathlib.Path(__file__).parent.parent/'talent_v2')); from paths import *; V2D=V2
import base; from base import *; D=D.merge(pd.read_parquet(V2D/'cibles.parquet'),on=['season','pid'],how='left'); base.D=D; YR=range(2020,2026); rng=np.random.default_rng(6)
for y,n in(('mrel','xG relatif (chiffres MP)'),('brel','BUTS relatifs')):
    a,b=pr(NOUS,y,YR),pr(MP,y,YR); ok=D[y].notna()&(D.n_d5>9000)&D.season.isin(YR)
    for s,m in(('tous',ok),('sans 2022-2023',ok&~D.season.isin([2022,2023])),('changent equipe',ok&(D.n_team!=D.team))):
        z=D[m]; w,v,p,q=z.n_d5.values,z[y].values,a[m].values,b[m].values; ids,inv=np.unique(z.pid,return_inverse=True); g=[np.flatnonzero(inv==i) for i in range(len(ids))]; d=[]
        for _ in range(1000): i=np.concatenate([g[k] for k in rng.integers(0,len(ids),len(ids))]); d.append(wr(p[i],v[i],w[i])-wr(q[i],v[i],w[i]))
        print(f'{n:26s} {s:16s} n={len(z)} v1 {wr(p,v,w):.4f} MP {wr(q,v,w):.4f} ecart {wr(p,v,w)-wr(q,v,w):+.4f} [{np.percentile(d,2.5):+.4f};{np.percentile(d,97.5):+.4f}]')
    print('   par saison',{s:round(wr(a[ok&(D.season==s)],D[y][ok&(D.season==s)],D.n_d5[ok&(D.season==s)])-wr(b[ok&(D.season==s)],D[y][ok&(D.season==s)],D.n_d5[ok&(D.season==s)]),4) for s in YR})
