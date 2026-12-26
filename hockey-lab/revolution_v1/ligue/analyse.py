"""(a) plafond, (b) nouvelles mesures, (c) d'ou vient le reste. Cibles 2016..2020 ; pentes apprises sur les AUTRES saisons (les notes, elles, ne voient que le passe)."""
import pathlib,numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore'); R0=pathlib.Path(__file__).resolve().parent.parent.parent; L=R0/'lab'; O=L/'revolution_v1/ligue'; rng=np.random.default_rng(3)
E=pd.read_parquet(O/'equipes.parquet').copy(); ce=lambda s,f:s-s.groupby(f.season).transform('mean'); rm=lambda v:np.sqrt(np.mean(v**2))
for h in('','_0','_1','_m0','_m1'): E['P'+h]=82*ce(E['pts'+h],E); E['dg'+h]=ce(E['gf'+h]-E['ga'+h],E); E['dx'+h]=ce(E['xgf'+h]-E['xga'+h],E)
F=E[E.season>=2016].reset_index(drop=True); fr=[np.flatnonzero(F.fr==k) for k in F.fr.unique()]; B=[np.concatenate([fr[i] for i in rng.integers(0,len(fr),len(fr))]) for _ in range(1000)]; ci=lambda fn:'[%.3g ; %.3g]'%tuple(np.nanpercentile([fn(i) for i in B],[2.5,97.5])); al=np.arange(len(F))
print('(a) PLAFOND, points par 82 matchs, n =',len(F))
def pf(i,ys=None):
    q=F.iloc[i]; q=q if ys is None else q[q.season.isin(ys)]; vt=q.P.var(); vl=(q.P_0-q.P_1).var()/4; return vt**.5,vl**.5,1-vl/vt
for nm,ys in(('2016-2020',None),('saisons de 82 matchs 2016-2018',[2016,2017,2018])):
    a=pf(al,ys); q=F if ys is None else F[F.season.isin(ys)]; print(f'{nm}: ecart type vrai {a[0]:.1f} | hasard (pairs/impairs) {a[1]:.2f} {ci(lambda i:pf(i,ys)[1])} | part previsible {a[2]:.2f} {ci(lambda i:pf(i,ys)[2])} | erreur moyenne toutes egales {q.P.abs().mean():.2f}, devin parfait {.798*a[1]:.2f}')
M=pd.read_parquet(O/'matchs_equipe.parquet'); M=M[M.season>=2016]; H=M[M.dom==1]
def sim(sd,ys,NS=60):
    o=[]
    for y in ys:
        m=H[H.season==y]; T=np.unique(np.r_[m.team,m.opp]); h=np.searchsorted(T,m.team); a=np.searchsorted(T,m.opp); mu=(m.gfT.mean()+m.gaT.mean())/2; hm=(m.gfT.mean()-m.gaT.mean())/2; n=np.bincount(h,minlength=len(T))+np.bincount(a,minlength=len(T)); po=(m.fin!='REG').mean()
        for _ in range(NS):
            t=rng.normal(0,sd,len(T)); d=t[h]-t[a]+hm; W=[]
            for k in range(25):
                gh=rng.poisson(np.clip(mu+d/2-.1,.5,None)); ga=rng.poisson(np.clip(mu-d/2-.1,.5,None)); g=gh-ga; ti=(g==0)|((np.abs(g)==1)&(rng.random(len(g))<.18)); w=np.where(ti,rng.random(len(g))<.5+.04*d,g>0); ph=np.where(w,2,ti*1); pa=np.where(~w,2,ti*1); W.append((np.bincount(h,ph,len(T))+np.bincount(a,pa,len(T)))*82/n)
            W=np.array(W); W-=W.mean(1,keepdims=True); ex=W.mean(0); r=(W-ex)*np.sqrt(25/24); o.append((W.std(),np.abs(r).mean(),r.std(),ti.mean()-po))
    return np.mean(o,0)
for nm,ys in(('2016-2020',range(2016,2021)),('2016-2018',range(2016,2019))):
    cible=F[F.season.isin(ys)].P.std(); g=[(s,*sim(s,ys,12)) for s in(.2,.3,.4,.5,.6)]; s=np.interp(cible,[x[1] for x in g],[x[0] for x in g]); r=sim(s,ys,40); print(f'simulation {nm}: force vraie {s:.2f} but/match (ecart type), ecart simule {r[0]:.1f} (vrai {cible:.1f}), devin parfait : erreur moyenne {r[1]:.2f}, ecart type du hasard {r[2]:.2f}, part previsible {1-(r[2]/r[0])**2:.2f}, exces de prolongations {r[3]:+.3f}')
c=lambda a,b:np.cov(F[a],F[b])[0,1]; print(f"force qui change en cours de saison : cov pairs/impairs {c('P_0','P_1'):.0f}, cov 1re/2e moitie {c('P_m0','P_m1'):.0f} (points^2), ecart {ci(lambda i:np.cov(F.P_0.values[i],F.P_1.values[i])[0,1]-np.cov(F.P_m0.values[i],F.P_m1.values[i])[0,1])}")
ar=.5*(1-(6.7/13.61)**2)/(1-(6.7/13.61)**2)
print('\n(b) NOTES ACTUELLES / NOUVELLES')
K0=['tir','an','tan','dn','pun']; zs=['z_t_def','z_iso_sortie','z_iso_terr','z_iso_retient','z_c_etouffe_xg']
for g in 'pr':
    for v in 'bn': F[f'no_{v}{g}']=sum(F[k+'_'+g] for k in K0+[f'jo_{v}',f'jd_{v}']); F[f'at_{v}{g}']=F[f'jo_{v}_{g}']+F['an_'+g]; F[f'de_{v}{g}']=F[f'jd_{v}_{g}']+F['dn_'+g]; F[f'atf_{v}{g}']=F[f'at_{v}{g}']+F['tir_'+g]+F['tan_'+g]
    F['z_'+g]=sum(F[z+'_'+g] for z in zs)/5
p0={(f,s+1):v for f,s,v in zip(E.fr,E.season,E.P)}; F['PRE']=[p0.get(k,0.) for k in zip(F.fr,F.season)]
for k in('xgf','xga','gf','ga'): F['Y'+k]=ce(F[k],F)
for k in [k for k in F if k[:3] in('no_','at_','de_','atf') or k in('z_p','z_r','PRE')]: F[k]=ce(F[k],F)
def loso(X,y,sel=None):
    p=np.zeros(len(F)); Z=F[X].values; v=F[y].values; w=F.n.values
    for s in range(2016,2021): t=(F.season!=s).values; q=~t; p[q]=Z[q]@np.linalg.lstsq(Z[t]*w[t,None]**.5,v[t]*w[t]**.5,rcond=None)[0]
    return p
co=lambda a,b,i=al:np.corrcoef(a[i],b[i])[0,1]; PR={}
for y,fa in(('P','no'),('dg','no'),('dx','no'),('Yxgf','at'),('Yxga','de'),('Ygf','atf'),('Yga','de')):
    v=F[y].values; u=82 if y!='P' else 1; un='buts/82' if y!='P' else 'points'
    for g in 'pr':
        S={'actuelles':[f'{fa}_b{g}'],'nouvelles':[f'{fa}_n{g}'],'act.+defense z':[f'{fa}_b{g}','z_'+g]}; q={k:loso(X,y) for k,X in S.items()}; PR[y,g]=q; b=q['actuelles']; t=f"{y:5s} glace {'prevue' if g=='p' else 'reelle'} ({un}) egales {u*np.abs(v).mean():.2f} | "+f"actuelles {u*np.abs(v-b).mean():.2f} (lien {co(b,v):.3f})"
        for k in('nouvelles','act.+defense z'): a=q[k]; dl=lambda i:co(a,v,i)-co(b,v,i); de=lambda i:u*(np.abs(v-a)-np.abs(v-b))[i].mean(); t+=f' | {k}: lien {dl(al):+.3f} {ci(dl)} erreur {de(al):+.2f} {ci(de)} saisons {sum(np.abs(v-a)[F.season==s].mean()<np.abs(v-b)[F.season==s].mean() for s in range(2016,2021))}/5'
        print(t)
v=F.P.values
for k,X in(('points passes seuls',['PRE']),('notes + points passes',['no_bp','PRE']),('nouvelles + points passes',['no_np','PRE'])): a=loso(X,'P'); print(f'{k}: erreur {np.abs(v-a).mean():.2f} lien {co(a,v):.3f}')
vt,vl,pv=pf(al)
for k,a in(('notes glace prevue',PR['P','p']['actuelles']),('notes glace reelle',PR['P','r']['actuelles']),('nouvelles glace prevue',PR['P','p']['nouvelles']),('points passes',loso(['PRE'],'P'))):
    fn=lambda i:(1-np.mean((v-a)[i]**2)/np.mean(v[i]**2))/pf(i)[2]; print(f'part du previsible deja captee, {k}: {fn(al):.2f} {ci(fn)}')
# controle : le gain defensif survit-il a une base plus souple (5c5, desavantage numerique et punitions separes) ?
for y in('Yxga','Yga'):
    for g in 'pr':
        F['d1']=ce(F['jd_b_'+g],F); F['d2']=ce(F['dn_'+g],F); F['d3']=ce(F['pun_'+g],F); q0=loso(['d1','d2','d3'],y); q1=loso(['d1','d2','d3','z_'+g],y); q2=loso(['z_'+g],y); u=F[y].values; dd=lambda i:82*(np.abs(u-q1)-np.abs(u-q0))[i].mean(); dl=lambda i:co(q1,u,i)-co(q0,u,i); print(f'controle {y} glace {g} : base souple lien {co(q0,u):.3f}, + defense z {dl(al):+.3f} {ci(dl)}, erreur {dd(al):+.2f} {ci(dd)} buts ; defense z seule {co(q2,u):.3f}')
print('\n(c) DECOMPOSITION de l\'erreur des notes (glace prevue), en points ; parts qui somment a 1')
a=np.polyfit(F.dg+ce(F.enf-F.ena,F),F.P,1)[0]; print(f'1 but d\'ecart par match = {a:.1f} points par 82 matchs ; {164/a:.1f} buts pour 2 points')
pp=PR['P','p']['actuelles']; pr_=PR['P','r']['actuelles']
def comp(h):
    G=lambda c:F[c+h]; so=82*ce(G('sow')-G('so')/2,F); C={'jeu (chances creees et accordees)':a*F['dx'+h],'finition':a*ce(G('gf')-G('xgf'),F),'gardiens':a*ce(G('xga')-G('ga'),F),'filets deserts':a*ce(G('enf')-G('ena'),F),'tirs de barrage':so}; C['matchs serres (reste)']=F['P'+h]-sum(C.values()); return C
C,C0,C1=comp(''),comp('_0'),comp('_1'); r=v-pp
C={k:x.values for k,x in C.items()}; J=C['jeu (chances creees et accordees)']; kt=np.array([np.polyfit(F.no_bp[F.season!=s],F.P[F.season!=s],1)[0] for s in F.season]); TI=kt*ce(F.tir_p+F.tan_p,F).values; pj={(f,s+1):x for f,s,x in zip(F.fr,F.season,J-(pr_-TI))}; OT={k:(pp-TI if k.startswith('jeu') else TI if k=='finition' else 0*TI) for k in C}
for k,x in C.items():
    y=x-OT[k]; z=pd.Series(y,F.index); ld={(f,s+1):q for f,s,q in zip(F.fr,F.season,y)}; w=[(q,ld[k2]) for q,k2 in zip(y,zip(F.fr,F.season)) if k2 in ld]; w=np.array(w); u,vv=C0[k].values-OT[k],C1[k].values-OT[k]; sh=lambda i:np.cov(y[i],r[i])[0,1]/r[i].var(ddof=1); tr=np.cov(u,vv)[0,1]
    print(f'{k:36s} part {sh(al):.2f} {ci(sh)} | ecart type {y.std():.1f} pts, dont vrai (pairs/impairs) {np.sign(tr)*abs(tr)**.5:.1f} | se repete l\'an suivant r={np.corrcoef(w.T)[0,1]:+.2f}')
print(f'hasard dans l\'erreur : {vl**2/np.mean(r**2):.2f} de la variance de l\'erreur ; reste a trouver {1-vl**2/np.mean(r**2):.2f}')
# recrues : remplacer la valeur fixe par la note apprise EN y (borne haute, indiscrete)
N=pd.read_parquet(O/'notes.parquet'); q=[]
for y in range(2016,2020):
    j=pd.read_parquet(L/f'xg_v2/jm_{y}.parquet'); j=j[(j.pos!='G')&(j.game//10000%100==2)]; nn=N[N.season==y].set_index('pid'); j=j[~j.pid.isin(N[N.season==y-1].pid)]; f0=N[(N.season==y-1)&(N.gp>=1)].groupby('isD')[['jo_b','jd_b','tir']].quantile(.25).sum(axis=1); d=j.pid.map(nn.jo_b+nn.jd_b+nn.tir)-(j.pos=='D').astype(int).map(f0); q.append(((d.fillna(0)*j.toi_ev/3600).groupby(j.team).sum()/j.groupby('team').game.nunique()).rename('rec').reset_index().assign(season=y))
F=F.merge(pd.concat(q),on=['team','season'],how='left'); m=(F.season<2020).values; rec=F.rec.fillna(0); rec=(rec-rec.groupby(F.season).transform('mean')).values; F['sr']=ce(F.sans_r,F)
R2=lambda p,m=slice(None):1-np.mean((v-p)[m]**2)/np.mean(v[m]**2)
sl=np.polyfit(F.no_br,F.P,1)[0]; print(f'variance des points expliquee : glace prevue {R2(pp):.3f}, glace reelle (blessures, echanges, choix) {R2(pr_):.3f}, difference {ci(lambda i:R2(pr_,i)-R2(pp,i))} ; 2016-2019 : glace reelle {R2(pr_,m):.3f}, + vraie valeur des recrues {R2(pr_+sl*rec,m):.3f} (difference {ci(lambda i:R2(pr_+sl*rec,i[m[i]])-R2(pr_,i[m[i]]))}) ; lien part de recrues / erreur {co(F.sr.values,v-pr_):+.2f} {ci(lambda i:co(F.sr.values,v-pr_,i))}')
# systeme : l'erreur de l'an passe (jeu) aide-t-elle ?
F['e1']=[pj.get(k,0.) for k in zip(F.fr,F.season)]; g=(F.season>=2017).values; x,y=F.e1.values,v-pr_; b=lambda i:(lambda k:np.polyfit(x[k],y[k],1)[0])(i[g[i]]); cc=lambda i:co(x,y,i[g[i]]); print(f'systeme : erreur de jeu de l\'an passe -> erreur en points cette annee : pente {b(al):.2f} {ci(b)}, lien {cc(al):+.2f} {ci(cc)}')
F.assign(pred=pp,pred_r=pr_).to_parquet(O/'analyse.parquet')
