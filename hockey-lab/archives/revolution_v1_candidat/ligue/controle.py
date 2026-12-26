"""controle : la defense z depasse-t-elle les buts contre de l'an passe (gardien, systeme) ? Detail par mesure."""
import sys,pathlib; src=(pathlib.Path(__file__).resolve().parent/'analyse.py').read_text(encoding='utf-8').split("print('\\n(c) DECOMPOSITION")[0]
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(src)
E['ga_']=ce(E.ga,E); E['xga_']=ce(E.xga,E); q={(f,s+1):v for f,s,v in zip(E.fr,E.season,E.ga_)}; q2={(f,s+1):v for f,s,v in zip(E.fr,E.season,E.xga_)}; F['GA1']=[q.get(k,0.) for k in zip(F.fr,F.season)]; F['XA1']=[q2.get(k,0.) for k in zip(F.fr,F.season)]
for y in('Yga','Yxga'):
    u=F[y].values; b=loso(['d1','d2','d3','GA1','XA1'],y)
    for g in 'pr': a=loso(['d1','d2','d3','GA1','XA1','z_'+g],y); dl=lambda i:co(a,u,i)-co(b,u,i); dd=lambda i:82*(np.abs(u-a)-np.abs(u-b))[i].mean(); print(y,g,f'base + defense de l\'an passe lien {co(b,u):.3f} | + defense z {dl(al):+.3f} {ci(dl)} erreur {dd(al):+.2f} {ci(dd)}')
for z in zs: x=ce(F[z+'_p'],F).values; print(z,'lien avec buts contre',round(co(x,F.Yga.values),2),'xG contre',round(co(x,F.Yxga.values),2),'points',round(co(x,F.P.values),2))