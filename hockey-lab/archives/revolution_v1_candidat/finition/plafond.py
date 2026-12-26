"""Etape 1 : plafond de la cible + fiabilite et portee de chaque signature. Saisons <=2020 comme cible seulement jusqu'a 2020 (2019->2020)."""
import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent)); from banc import *
X=pd.read_parquet(R0/'lab/revolution_v1/finition/tirs.parquet'); X=X[X.season<=2020]
y=T['finition'][0].copy(); a=X.groupby(['shooter','season']).but.agg(['sum','size']); a.index.names=['pid','season']; r=(100*a['sum']/a['size']).reindex(pd.MultiIndex.from_arrays([D.pid,D.season+1])); ok=y.notna()&(D.season<2020)&(T['finition'][1]>60); print('cible refaite, r=',np.corrcoef(r.values[ok],y[ok])[0,1])
pos=X.groupby('shooter').isD.mean()>.5; X['n']=X.groupby(['season','shooter']).game.rank('dense').astype(int)%2
def cor(u,v,w): u=u-np.average(u,weights=w);v=v-np.average(v,weights=w); return (w*u*v).sum()/np.sqrt((w*u*u).sum()*(w*v*v).sum())
rng=np.random.default_rng(1)
for nm,mn in(('cible (2017-2020, >60 tirs)',60),):
    z=X[X.season.between(2017,2020)]; h=z.groupby(['season','shooter','n']).but.agg(['sum','size']).unstack().dropna(); w=(h['size'][0]+h['size'][1]); h=h[w>mn]; w=w[w>mn]; u=h['sum'][0]/h['size'][0]; v=h['sum'][1]/h['size'][1]; d=pos.reindex(h.index.get_level_values(1)).values
    for q in(0,1):
        m=d==q; f=lambda i:(lambda c:2*c/(1+c))(cor(u.values[m][i],v.values[m][i],w.values[m])if isinstance(i,slice) else cor(u.values[m][i],v.values[m][i],w.values[m][i])); b=[f(rng.integers(0,m.sum(),m.sum())) for _ in range(300)]; lo,hi=np.percentile(b,[2.5,97.5]); s=lambda x:np.sqrt(max(0,x))
        # autre calcul, sans tirage pair/impair : variance observee moins variance des tirs
        zz=z[pos.reindex(z.shooter).values==q]; k=zz.assign(v=zz.xg_cal*(1-zz.xg_cal)).groupby(['season','shooter']).agg(s=('but','sum'),n=('but','size'),v=('v','sum')); k=k[k.n>mn]; t=k.s/k.n; vo=np.average((t-np.average(t,weights=k.n))**2,weights=k.n); vb=np.average(k.v/k.n**2,weights=k.n)
        print(nm,['att','def'][q],m.sum(),f'fiabilite {f(slice(None)):.3f} plafond {s(f(slice(None))):.3f} [{s(lo):.3f};{s(hi):.3f}] | par variance : plafond {s(1-vb/vo):.3f}, ecart-type vrai {100*s(vo-vb):.2f} buts/100 tirs, bruit {100*s(vb):.2f}')
X['xg2']=0
print('signature : r annee a annee | r avec la finition de la saison suivante, puis partielle au dela de la finition actuelle (2012-2019 -> +1, >60 tirs)')
C=[c for c in X if c.startswith('r_')]+['but']; A=X.groupby(['shooter','season'])[C].agg('mean'); N=X.groupby(['shooter','season']).size(); A=A[N>60]; N=N[N>60]; B=A.reset_index().assign(season=lambda q:q.season-1).set_index(['shooter','season']); M=A.join(B,rsuffix='_n',how='inner'); w=N.reindex(M.index).values.astype(float); dd=pos.reindex(M.index.get_level_values(0)).values
for c in C:
    o=[]
    for q in(0,1):
        m=dd==q; e=M[m]; W=w[m]; r1=cor(e[c].values,e[c+'_n'].values,W); r2=cor(e[c].values,e['but_n'].values,W); rb_=cor(e.but.values,e.but_n.values,W); r3=cor(e[c].values,e.but.values,W); o.append(f'{r1:.2f} | {r2:+.3f} {(r2-r3*rb_)/np.sqrt((1-r3**2)*(1-rb_**2)):+.3f}')
    print(f'{c:10s} att {o[0]}   def {o[1]}')
