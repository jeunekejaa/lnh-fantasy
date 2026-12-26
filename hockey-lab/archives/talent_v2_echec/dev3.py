"""DEV seulement (2015-2019) : le nouvel impact complete-t-il la v1 ? Peu de combinaisons, fixees d'avance. Aucune lecture de 2020-2025."""
import sys; sys.argv=['duel2.py','rien']
import base,pandas as pd,numpy as np; from base import *
YR=range(2015,2020); C=pd.read_parquet(OUT/'cibles.parquet'); D=D.merge(C,on=['season','pid'],how='left')
# relatif en BUTS deja realise : saison en cours et precedente (la ligne 'season'=s-1 des cibles decrit la saison s)
for k in(0,1): D=D.merge(C.assign(season=C.season+1+k)[['season','pid','brel']].rename(columns={'brel':f'br{k}'}),on=['season','pid'],how='left')
D[['br0','br1']]=D[['br0','br1']].clip(-4,4).fillna(0)
I=pd.concat([pd.read_parquet(OUT/f'imp2_{k}.parquet') for k in(0,1)]); K=['O','Df','Og','Dg']; D=D.merge(I[I.v=='rho0.55_pri0_eq50_lp120'].drop(columns='v'),on=['season','pid'],how='left'); D[K]=D[K].fillna(0); base.D=D
MPX=[c for c in MP if c not in BOX]; SETS={'MoneyPuck':MP,'v1':NOUS,'v1 + equipe':NOUS+K,'v1 + buts relatifs':NOUS+['br0','br1'],'v1 + equipe + buts relatifs':NOUS+K+['br0','br1'],'MP + buts relatifs (temoin)':MP+['br0','br1'],'v1 + equipe + MP (pas maison)':NOUS+K+MPX}
P={}; M={}
for y in('mrel','brel'):
    a=D.season.isin(YR)&D[y].notna()&(D.n_d5>9000); M[y]=(a,a&(D.n_team!=D.team))
    for n,F in SETS.items(): P[n,y]=pr(F,y,YR)
sc=lambda n,y,m,i=slice(None):wr(P[n,y][m].values[i],D[y][m].values[i],D.n_d5[m].values[i])
rng=np.random.default_rng(1); BS={}
for y in M:
    for j,m in enumerate(M[y]):
        ids,inv=np.unique(D.pid[m],return_inverse=True); g=[np.flatnonzero(inv==i) for i in range(len(ids))]; BS[y,j]=[np.concatenate([g[k] for k in rng.integers(0,len(ids),len(ids))]) for _ in range(200)]
for n in SETS:
    o=[sc(n,y,m) for y in M for m in M[y]]; b=[np.mean([sc(n,y,M[y][j],BS[y,j][r])-sc('MoneyPuck',y,M[y][j],BS[y,j][r]) for y in M for j in(0,1)]) for r in range(200)]
    print(f'{n:32s} xG MP tous {o[0]:.3f} changent {o[1]:.3f} | buts tous {o[2]:.3f} changent {o[3]:.3f} | moyenne {np.mean(o):.4f} | vs MP {np.mean(b):+.4f} [{np.percentile(b,2.5):+.4f};{np.percentile(b,97.5):+.4f}]')
