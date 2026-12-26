import sys,pathlib,subprocess,numpy as np,pandas as pd
V=pathlib.Path(__file__).resolve().parent; R=V.parent
if len(sys.argv)>1:
    b=pathlib.Path(sys.argv[1]); sys.path.insert(0,str(b/'talent_v1')); import duel; from duel import *
    D['tal']=pr(NOUS,'y_iso',range(2020,2027)); q=D[D.season>=2020].copy(); q['p']=pr(NOUS,'y_net',range(2020,2026)); q[['pid','season','isD','gp','tal','ev_o0','ev_d0','mult','xev_60','p','y_net','n_d5']].to_parquet(V/f'tal_{sys.argv[2]}.parquet'); sys.exit()
P=[subprocess.Popen([sys.executable,__file__,str(b),n]) for b,n in((R,'v21'),(V,'v22'))]; assert not any(p.wait() for p in P)
a,b=[pd.read_parquet(V/f'tal_{n}.parquet') for n in('v21','v22')]; m=a.merge(b,on=['pid','season'],suffixes=('1','2')); nm=pd.read_csv(R/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid').joueur; m['nom']=m.pid.map(nm)
def wr(x,y,w): x,y=x-np.average(x,weights=w),y-np.average(y,weights=w); return (w*x*y).sum()/np.sqrt((w*x*x).sum()*(w*y*y).sum())
z=m[(m.season.between(2023,2025))&m.y_net1.notna()&(m.n_d51>9000)]; print('prevision vrais buts 5c5 saison suivante, 2023-2025 n=',len(z),'v2.1',round(wr(z.p1,z.y_net1,z.n_d51),4),'v2.2',round(wr(z.p2,z.y_net1,z.n_d51),4))
n=m[(m.season==2026)&(m.gp1>=20)].copy()
for k in '12': n['r'+k]=n.groupby('isD1')['tal'+k].rank(pct=True)*100
n['d']=n.r2-n.r1; print('2026-27 n=',len(n),'correlation talent',round(n.tal1.corr(n.tal2),5),'changement de rang moyen',round(n.d.abs().mean(),2),'max',round(n.d.abs().max(),1)); print(pd.concat([n.nsmallest(5,'d'),n.nlargest(5,'d'),n[n.nom.isin(['Cole Caufield','Connor McDavid','Nick Suzuki'])]])[['nom','r1','r2','d']].round(1).to_string(index=False))
X=[pd.read_parquet(b/'lab/xg_v2/xg_final.parquet',columns=['season','goalie','goal','xg_cal','en']) for b in(R,V)]; g=[x[(x.season==2025)&(x.en==0)].assign(s=lambda d:d.xg_cal-d.goal).groupby('goalie').agg(s=('s','sum'),n=('goal','size')) for x in X]; q=g[0].join(g[1],rsuffix='2'); q=q[q.n>800]; q['d']=q.s2-q.s; gn=pd.read_csv(R/'donnees_xg/gardiens.csv',encoding='utf-8-sig').drop_duplicates('goalie',keep='last').set_index('goalie').gardien; q['nom']=q.index.map(gn); print('gardiens 2025-26 : changement moyen de buts sauves',round(q.d.mean(),2),'min/max',round(q.d.min(),2),round(q.d.max(),2)); print(q.nsmallest(4,'d')[['nom','s','s2','d']].round(1).to_string(index=False))