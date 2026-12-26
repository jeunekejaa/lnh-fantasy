from eff import *
import sys
rng=np.random.default_rng(5); N={0:'attaquants',2:'defenseurs'}
for sx in('1','3'):
    L=pd.read_csv(O/f'duo_moities{sx}.csv'); L=L[L.j==1]; ab=pd.read_parquet(O/f'duo_ab{sx}.parquet'); d=pd.read_parquet(O/f'duos{sx}.parquet')
    for t in(0,2):
        for k in('pairs','saison'):
            f=lambda lab:(lambda q:q.c.sum()/q.w.sum())(L[(L.t==t)&(L.k==k)&(L.lab==lab)]); n0,n1=f('nul'),f('chimie.3'); z=ab[(ab.k==k)&(ab.t==t)]; c=(z.a*z.b*z.w).to_numpy(); w=z.w.to_numpy(); B=[]
            q=L[(L.t==t)&(L.k==k)]; ns=q[q.lab=='nul'].assign(r=lambda v:v.c/v.w).r; sn=ns.std()/np.sqrt(len(ns))
            for _ in range(1000): i=rng.integers(0,len(c),len(c)); B.append((c[i].sum()/w[i].sum()-n0-rng.normal(0,sn))/(n1-n0)*.09)
            s=lambda v:np.sign(v)*np.sqrt(abs(v)); v=(c.sum()/w.sum()-n0)/(n1-n0)*.09; print(f"prior x{sx} {N[t]} {k}: cov vrai {c.sum()/w.sum():.4f} nul {n0:.4f} chimie.3 {n1:.4f} -> ecart-type chimie {s(v):.3f} xG/60 [{s(np.percentile(B,2.5)):+.3f};{s(np.percentile(B,97.5)):+.3f}] n={len(c)}")
        a=d[(d.ty==t)&(d['T']>6000)]; m=a.merge(a.assign(y=a.y-1),on=['y','i','j'],suffixes=('','2')); w=np.minimum(m['T'],m.T2) if 'T2' in m else m['T']; u,v=(m.r1/m['T']).to_numpy(),(m.r12/m.T2).to_numpy(); w=w.to_numpy(); B=[(lambda i:wc(u[i],v[i],w[i]))(rng.integers(0,len(m),len(m))) for _ in range(500)]
        print(f"   memes duos saison suivante n={len(m)} r={wc(u,v,w):+.3f} [{np.percentile(B,2.5):+.3f};{np.percentile(B,97.5):+.3f}]")
