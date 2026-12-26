"""python essai.py banc nom1 nom2 ... (chacun seul) | ensemble nom1 nom2 | noms | injection"""
import sys,time; A=sys.argv[1:]; sys.argv=['x']
import numpy as np,pandas as pd
from mesure import mesures,O,R
if A[0] in ('banc','ensemble'):
    from banc import juge,D
    M=mesures(); print('saisons D',D.season.min(),D.season.max(),list(M))
    if A[0]=='ensemble': juge({k:M[k] for k in A[1:]})
    else:
        for k in A[1:]: t=time.time(); print('##',k,flush=True); juge({k:M[k]},cas=('net','attaque','defense')); print('%.0fs'%(time.time()-t),flush=True)
if A[0]=='noms':
    import glob,json; M=mesures(); s=M['herit_net30'].xs(2019,level=1)*108000; q=pd.read_parquet(O/'j_2019.parquet').groupby('pid').e30.sum(); s=s[q.reindex(s.index)>12000].sort_values()
    print(R); print('net xG par 60 min de glace x30 s ; haut',s.tail(5)[::-1].round(3).to_dict(),'bas',s.head(5).round(3).to_dict())
if A[0]=='injection':
    # effet vrai connu, sd 0,2 xG/60 net, ajoute dans les 30 s apres chaque sortie : la methode le retrouve-t-elle ?
    src=(R/'revolution_v1/heritage/base.py').read_text(encoding='utf-8'); mark="    e=ev.g.values*T+ev.t.values; typ="
    inj="    _p=pr.pid.values[~G]; _u,_i=np.unique(_p,return_inverse=True); _z=np.random.default_rng(1).normal(0,.2/3600,len(_u)); INJ.update(zip(_u,_z)); _b=B[~G]; _pe=np.where(_b%T>0,((_b%T-1)//1200+1)*1200,1200)+_b//T*T; _v=np.minimum(_b+30,_pe)\n    for _s in (0,1): _m=(S[~G]==_s)&(_v>_b); X[_s]+=np.cumsum(np.bincount(_b[_m],_z[_i][_m],N+1)-np.bincount(_v[_m],_z[_i][_m],N+1))[:N]*ok\n"
    assert src.count(mark)==1; src=src.replace(mark,inj+mark).split("if __name__")[0]; import tempfile,pathlib
    INJ={}; g=dict(INJ=INJ,__file__=str(R/'revolution_v1/heritage/base.py'),__name__='inj'); exec(src,g); t=O/'inj'; t.mkdir(exist_ok=True); g['O']=t; g['saison'](2016,g['xg'])
    a=pd.read_parquet(t/'j_2016.parquet'); b=pd.read_parquet(O/'j_2016.parquet'); f=lambda d:d.groupby(['pid','moitie'])[['tf30','tg30','e30']].sum()
    a,b=f(a),f(b); dl=((a.tf30-a.tg30)-(b.tf30-b.tg30))/b.e30*3600; tot=a.groupby('pid').sum(); ok=tot.e30>15000; v=(tot.tf30-tot.tg30)/tot.e30*3600; z=pd.Series(INJ)*3600
    ch=((a.tf30-a.tg30)/a.e30).unstack()[ok]; print('n',ok.sum(),'pente retrouvee/vraie %.2f'%np.polyfit(z.reindex(v[ok].index),v[ok],1)[0],'corr avec le vrai %.2f'%np.corrcoef(z.reindex(v[ok].index),v[ok])[0,1],'moitie/moitie %.3f'%np.corrcoef(ch[0],ch[1])[0,1])
