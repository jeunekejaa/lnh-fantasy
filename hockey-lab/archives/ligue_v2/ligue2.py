"""Ligue sans noms v2 : gardiens et systeme d'equipe. Regles : GEL.md"""
import sys,pathlib; ICI=pathlib.Path(__file__).resolve().parent; R0=ICI.parent; src=(R0/'ligue_v1/ligue.py').read_text(encoding='utf-8').split("print('\\nA. LA DEFENSE")[0]; sys.argv=['x','conf']; __file__=str(R0/'ligue_v1/ligue.py'); exec(src)
sv_=(R0/'gardiens_v1/match.py').read_text(encoding='utf-8').split("YR=range(2014,2020)")[0]; ns={'__file__':str(R0/'gardiens_v1/match.py'),'__name__':'gm'}; sys.argv=['x','conf']; exec(sv_,ns); G=ns['G']; HL,K=250,200
def gard(y):                                                                   # note a la fin de y-1, appliquee aux tirs recus en y
    p=G[G.season<y]; deb=G[G.season==y].date.min(); f=.5**((deb-p.date).dt.days/HL); t=(p.r*f).groupby(p.goalie).sum()/((p.v*f).groupby(p.goalie).sum()+K); z=G[G.season==y]; b=z.goalie.map(t).fillna(0)*z.v; return b.groupby(z.opp).sum()/z.groupby('opp').game.nunique()
E['G']=[0.]*len(E); E['dg']=E.gf-E.ga; E['dx']=E.xgf-E.xga; E['no']=E.att+E.df+E.pun
for y in TOUS: q=E.season==y; E.loc[q,'G']=E.team[q].map(gard(y)).values
for c in('dg','dx','no','G'): E[c]=ce(E,c)
def prec(c): m={(f,s+1):v for f,s,v in zip(E.fr,E.season,E[c])}; return np.array([m.get(k,0.) for k in zip(E.fr,E.season)])
x0=x[x.season==2017]; n0=pd.read_parquet(MV/'matchs_2017.parquet'); gp=pd.concat([n0.H,n0.A]).value_counts(); E['PRE']=prec('dg'); E['SYS']=prec('dx')-prec('no')
def pts(y): m=pd.read_parquet(MV/f'matchs_{y}.parquet'); h=m.hs>m.as_; o=m.fin!='REG'; t=pd.concat([pd.DataFrame(dict(t=m.H,p=np.where(h,2,o*1))),pd.DataFrame(dict(t=m.A,p=np.where(~h,2,o*1)))]).groupby('t').p.mean()*82; return t
E['pts']=np.nan
for y in TOUS: q=E.season==y; E.loc[q,'pts']=E.team[q].map(pts(y)).values
E['pc']=ce(E,'pts'); VAR={'notes':['no'],'notes+G':['no','G'],'notes+G+SYS':['no','G','SYS'],'notes+G+SYS+PRE':['no','G','SYS','PRE'],'PRE seul':['PRE']}; 
for v,X_ in VAR.items():
    E[v]=np.nan
    for y in CONF:
        a=E[(E.season<y)&(E.season>(2018 if 'PRE' in X_ or 'SYS' in X_ else 0))]; t=E.season==y; s=a[X_].std(); Z=a[X_]/s; b=np.linalg.solve(Z.T@Z+5*np.eye(len(X_)),Z.T@a.pc); E.loc[t,v]=(E.loc[t,X_]/s).values@b
f=E[E.season.isin(CONF)].reset_index(drop=True); err=lambda f,v:np.abs(f[v]-f.pc).mean(); co=lambda f,v:f[v].corr(f.pc); print('toutes egales : erreur',round(f.pc.abs().mean(),2))
for v in VAR: print(f'{v:17s} lien {co(f,v):.3f} erreur {err(f,v):.2f} points')
for a,b in(('notes+G','notes'),('notes+G+SYS','notes+G'),('notes+G+SYS+PRE','notes+G+SYS'),('notes+G','PRE seul'),('notes+G+SYS','PRE seul')):
    q=boot(f,lambda z:np.array([co(z,a)-co(z,b),err(z,a)-err(z,b)])); w=sum(err(f[f.season==y],a)<err(f[f.season==y],b) for y in CONF); print(f'{a} contre {b}: lien {co(f,a)-co(f,b):+.3f} [{q[0][0]:+.3f};{q[1][0]:+.3f}] erreur {err(f,a)-err(f,b):+.2f} [{q[0][1]:+.2f};{q[1][1]:+.2f}] saisons {w}/5')
print('gardien : pente en buts',np.round(np.linalg.lstsq(f[['G']].values,-(ce(f,'ga')-ce(f,'xga')).values,rcond=None)[0],2),'| lien avec buts evites reels',round(f.G.corr(-(ce(f,'ga')-ce(f,'xga'))),3)); print('ecart type en buts par 82 matchs : notes',round(82*f.no.std(),1),'gardiens',round(82*f.G.std(),1),'systeme',round(82*f.SYS.std(),1))
E.to_parquet(R0/'lab/situations_v1/equipes_ligue2.parquet')