"""EDGE apporte-t-il quelque chose que v1 (ou MoneyPuck) ne sait pas deja ? Correction apprise sur les erreurs passees, hors echantillon.
dev : saisons 2022 et 2023 (-> 2023-24 et 2024-25). conf <groupe> <alpha> : 2024 et 2025 (-> 2025-26 et debut 2026-27), lecture unique."""
import sys,json; sys.path.append(str(__import__('pathlib').Path(__file__).parent.parent/'talent_v2'))
MODE,ARG=sys.argv[1],sys.argv[2:]; import numpy as np,pandas as pd; from paths import *; EDGE=OUT/'brut'; V2D=V2
import base; from base import *; from sklearn.linear_model import Ridge
C=pd.read_parquet(V2D/'cibles.parquet'); D=D.merge(C,on=['season','pid'],how='left'); R=[]
for f in EDGE.glob('d_*.json'):
    o=json.loads(f.read_text(encoding='utf-8'))
    if 'skatingSpeed' not in o: continue
    _,p,y=f.stem.split('_'); s={x['locationCode']:x['shots'] for x in o['sogSummary']}; z=o['zoneTimeDetails']; g=lambda a:(a or {}).get('imperial')
    R.append(dict(pid=int(p),season=int(y),vmax=g(o['skatingSpeed']['speedMax']),burst=o['skatingSpeed']['burstsOver20']['value'],dist=g(o['totalDistanceSkated']),tir=g(o['topShotSpeed']),hd=s.get('high',0),oz=z.get('offensiveZoneEvPctg'),nz=z.get('neutralZonePctg')))
E=pd.DataFrame(R); D=D.merge(E,on=['pid','season'],how='left'); h=D.ctoi/3600; D['burst']=np.sqrt(D.burst/h); D['dist']/=h; D['hd']/=h; D['lt']=np.log(h); G={'physique':['vmax','burst','dist','tir'],'zones':['oz','nz','hd']}; G['tout']=G['physique']+G['zones']
for c in G['tout']:                                                          # compare a la saison + position, a temps de glace egal
    D[c]=pd.to_numeric(D[c])
    for _,i in D[D[c].notna()].groupby(['season','isD']).groups.items():
        x,l=D.loc[i,c],D.loc[i,'lt']; b=np.polyfit(l,x,1); r=x-np.polyval(b,l); D.loc[i,c]=(r/r.std()).clip(-3,3)
D['a_e']=D.vmax.notna(); D[G['tout']]=D[G['tout']].fillna(0); base.D=D
if MODE=='dev': print('fiches',E.groupby('season').size().to_dict(),'| couverture',D[D.season>=2021].groupby('season').a_e.mean().round(3).to_dict())
Y={'mrel':'xG relatif (chiffres MP)','brel':'buts relatifs','y_pts':'points/60','y_toi':'temps de glace'}; TE=(2022,2023) if MODE=='dev' else (2024,2025); GA=[(g,a) for g in G for a in(300,3000)] if MODE=='dev' else [(ARG[0],float(ARG[1]))]
rng=np.random.default_rng(4); res={}
for y,n in Y.items():
    B={'v1':pr(NOUS,y,range(2021,max(TE)+1)),'MP':pr(MP,y,range(2021,max(TE)+1))}; ok=D[y].notna()&(D.n_d5>(9000 if MODE=='dev' else 5000))&D.a_e&(D.car<164); t=ok&D.season.isin(TE); P=dict(B)
    for b in B:
        for g,a in GA:
            q=B[b].copy()
            for s in TE:
                for d in(0,1):                                                # A et D separes : la vitesse n'a pas le meme sens
                    tr=ok&(D.season<s)&(D.season>=2021)&(D.isD==d); te=(D.season==s)&(D.isD==d); m=Ridge(alpha=a).fit(D.loc[tr,G[g]],(D[y]-B[b])[tr],sample_weight=D.n_d5[tr]/D.n_d5[tr].mean()); q[te]+=m.predict(D.loc[te,G[g]])
            P[f'{b}+{g}/{a:g}']=q
    z=D[t]; w=z.n_d5.values; v=z[y].values; ids,inv=np.unique(z.pid,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; BS=[np.concatenate([gr[k] for k in rng.integers(0,len(ids),len(ids))]) for _ in range(400)]; A={k:x[t].values for k,x in P.items()}
    print(f'\n{n} : n={len(z)}')
    for k,x in A.items():
        l=f'  {k:20s} {wr(x,v,w):.4f}'; r=k.split('+')[0]
        for ref in dict.fromkeys([r,'MP']):
            if ref!=k: dd=[wr(x[i],v[i],w[i])-wr(A[ref][i],v[i],w[i]) for i in BS]; e=wr(x,v,w)-wr(A[ref],v,w); l+=f' | vs {ref} {e:+.4f} [{np.percentile(dd,2.5):+.4f};{np.percentile(dd,97.5):+.4f}]'; res.setdefault((k,ref),[]).append(e)
        print(l)
print('\nMOYENNE des 2 cibles de talent (xG relatif, buts relatifs)'); [print(f'  {k:20s} vs {r}: {np.mean(e[:2]):+.4f}') for (k,r),e in res.items() if '+' in k]
