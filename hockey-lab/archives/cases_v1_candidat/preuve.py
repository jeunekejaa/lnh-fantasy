"""Les poids sont-ils les bons ? Mesure seulement, aucun reglage.
preuve.py poids  : poids appris (saisons passees) contre 1000 melanges au hasard, poids egaux, et le meilleur melange possible (triche : appris sur les saisons testees)
preuve.py stable : poids appris sur 2 epoques separees + intervalle des poids (reechantillonnage par joueur)
preuve.py equipe : les notes des joueurs, connues AVANT la saison, contre la vraie difference de buts de leur equipe"""
import sys; QUOI=sys.argv[1]; sys.argv=['x','dev']
from positif import *; import positif
YR=range(2020,2026); rng=np.random.default_rng(11)
def donnees(k): y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&D.season.isin(YR)&(D.gp>=20); return y,w,ok
def corr(p,y,w,ok): q=cw(p[ok].astype(float),y[ok],w[ok],D.isD[ok]); return (q.w*q.p*q.y).sum()/np.sqrt((q.w*q.p**2).sum()*(q.w*q.y**2).sum())
def ajuste(k,masque,rep=None):                                                  # poids sur un ensemble de lignes donne
    y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(g).transform('mean'); s=np.array([SENS[k][m] for m in CASES[k]]); K={}
    for d in (0,1):
        i=np.flatnonzero((ok&masque&(D.isD==d)).values); i=i if rep is None else i[np.repeat(np.arange(len(i)),rep[i])]; Z=F[CASES[k]].values[i]*s; ww=w.values[i]; r=np.sqrt(ww/ww.mean()); Y=yc.values[i]/yc.values[i].std(); mu=np.average(Z,axis=0,weights=r*r); my=np.average(Y,weights=r*r)
        K[d]=nnls(np.r_[(Z-mu)*r[:,None],np.eye(len(s))*np.sqrt(AL)],np.r_[(Y-my)*r,np.zeros(len(s))])[0]*s
    return K
note_=lambda k,K:pd.Series(np.where(D.isD==1,F[CASES[k]].values@K[1],F[CASES[k]].values@K[0]),D.index)
if QUOI=='poids':
    for k in CASES:
        y,w,ok=donnees(k); s=np.array([SENS[k][m] for m in CASES[k]]); r=corr(pos(k,YR),y,w,ok); eg=corr(note_(k,{0:s,1:s}),y,w,ok); mx=corr(note_(k,ajuste(k,D.season.isin(YR))),y,w,ok); h=np.array([corr(note_(k,{0:s*rng.dirichlet(np.ones(len(s))),1:s*rng.dirichlet(np.ones(len(s)))}),y,w,ok) for _ in range(1000)])
        print(f'{k:11s} appris {r:.3f} | egaux {eg:.3f} | hasard median {np.median(h):.3f} meilleur des 1000 {h.max():.3f} | battus {100*(h<r).mean():.1f} % | plafond (triche) {mx:.3f}',flush=True)
if QUOI=='stable':
    for k in CASES:
        A1,A2=ajuste(k,D.season<=2018),ajuste(k,D.season.between(2019,2025)); n1,n2=note_(k,A1),note_(k,A2); z=(D.season==2026)&(D.gp>=20); c=[n1[z&(D.isD==d)].corr(n2[z&(D.isD==d)]) for d in(0,1)]; rk=lambda n:n[z].groupby(D.isD[z]).rank(pct=True)*100; e=(rk(n1)-rk(n2)).abs()
        P=D.pid.values; u,inv=np.unique(P,return_inverse=True); B=[]
        for _ in range(60): b=ajuste(k,D.season<2026,np.bincount(rng.integers(0,len(u),len(u)),minlength=len(u))[inv])[0]; B.append(100*np.abs(b)/np.abs(b).sum())
        lo,md,hi=np.percentile(B,[5,50,95],axis=0); o=np.argsort(-md)
        print(f'{k:11s} notes 2026-27 avec poids 2012-18 ou 2019-25 : lien A {c[0]:.3f} D {c[1]:.3f} ; ecart de rang moyen {e.mean():.1f}\n     poids (A, 90 %) : '+', '.join(f'{CASES[k][i]} {md[i]:.0f} [{lo[i]:.0f}-{hi[i]:.0f}]' for i in o if hi[i]>=3),flush=True)
if QUOI=='equipe':
    sys.path.insert(0,str(R/'valeur_v1')); import note; Q=pd.DataFrame({k:pos(k,range(2016,2026))*(-1 if k=='defense' else 1) for k in CASES}); G=[D.season,D.isD]; Q=(Q-Q.groupby(G).transform('mean'))/Q.groupby(G).transform('std')
    Q['note globale']=note.V.total.reindex(D.index); Q['points par match']=D.pts-D.pts.groupby(G).transform('mean')
    J=pd.concat([pd.read_parquet(XG/f'jm_{y}.parquet',columns=['game','season','team','opp','pid','toi','G']) for y in range(2017,2027)]); g1=J.groupby(['season','game','team','opp']).G.sum().reset_index(); g2=g1.merge(g1[['game','team','G']].rename(columns={'team':'opp','G':'GA'}),on=['game','opp']); print('colonnes saison',sorted(g1.season.unique())[:3])
    E=g2.assign(d=g2.G-g2.GA).groupby(['season','team']).d.mean(); j=J[J.season.between(2017,2025)].groupby(['season','team','pid']).toi.sum().reset_index(); j['season']-=1
    m=j.merge(D[['pid','season']].join(Q),on=['pid','season'],how='left'); C=list(Q); t=m[C].fillna(0).mul(m.toi,axis=0).groupby([m.season,m.team]).sum(); t=t.div(m.groupby(['season','team']).toi.sum(),axis=0); y=pd.Series([E.get((s+1,a),np.nan) for s,a in t.index],t.index); print(len(t),'equipes-saisons',y.isna().sum(),'sans resultat')
    t=t-t.groupby(level=0).transform('mean'); y=y-y.groupby(level=0).transform('mean'); eq=t.index.get_level_values(1).values; U=np.unique(eq); ix={a:np.flatnonzero(eq==a) for a in U}; B=[np.concatenate([ix[a] for a in rng.choice(U,len(U))]) for _ in range(1000)]
    for c in C: v=[np.corrcoef(t[c].values[i],y.values[i])[0,1] for i in B]; print(f'{c:18s} lien avec la difference de buts de l equipe {np.corrcoef(t[c],y)[0,1]:+.2f} [{np.percentile(v,2.5):+.2f};{np.percentile(v,97.5):+.2f}]')
