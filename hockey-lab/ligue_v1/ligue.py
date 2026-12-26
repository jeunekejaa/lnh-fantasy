"""Ligue sans noms v1. Regles : GEL.md. ligue.py dev|conf. Lecture seule des modeles ; n'ecrit que dans son dossier."""
import sys,pathlib; MODE=sys.argv[1]; ICI=pathlib.Path(__file__).resolve().parent; R0=ICI.parent
for p in('valeur_v1','cases_v1'): sys.path.insert(0,str(R0/p))
sys.argv=['x','dev']; import positif as P; from note import *
rng=np.random.default_rng(7); DEV=[2018,2019,2020]; CONF=[2021,2022,2023,2024,2025]; TOUS=DEV+(CONF if MODE=='conf' else []); LUS=CONF if MODE=='conf' else DEV; print('MODE',MODE,'saisons recreees',LUS)
# 1. taux par heure de chaque partie de la note, connus a la fin de s
CO=['jo','jd','tir','an','tan','dn','pun']; TX=pd.DataFrame({c:V[c]/(D[M[c]]*84/60).where(D[M[c]]>.01) for c in CO}); TX['pid']=D.pid; TX['cible']=D.season+1; TX['isD']=D.isD; TX['teamS']=D.team; TX=TX[(D.gp>=1)&D.tal.notna()]
QT=TX.groupby(['cible','isD'])[CO].quantile(.25); EX=dict(jo='toi_ev',jd='toi_ev',tir='toi_ev',an='toi_pp',tan='toi_pp',dn='toi_sh',pun='toi')
x=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','team','opp','goal','xg_cal','en']); x=x[(x.en==0)&x.season.isin(range(2017,2026))]
def saison(y):
    j=pd.read_parquet(XG/f'jm_{y}.parquet'); j=j[j.pos!='G'].copy(); j['isD']=(j.pos=='D')*1; j=j.merge(TX[TX.cible==y].drop(columns=['cible','isD']),on='pid',how='left'); j['sans']=j.jo.isna()
    for c in CO: q=j.isD.map(QT.loc[y][c]); j[c]=j[c].where(~j.sans,q).fillna(0)*j[EX[c]]/3600
    a=j.groupby('team')[CO].sum(); n=j.groupby('team').game.nunique(); a=a.div(n,axis=0); ch=j[(j.teamS!=j.team)&~j.sans]; a['ch_att']=(ch.jo+ch.an).groupby(ch.team).sum()/n; a['ch_def']=(ch.jd+ch.dn).groupby(ch.team).sum()/n; a['sans']=(j.toi*j.sans).groupby(j.team).sum()/j.groupby('team').toi.sum()
    s=x[x.season==y]; a['xgf']=s.groupby('team').xg_cal.sum()/n; a['xga']=s.groupby('opp').xg_cal.sum()/n; a['gf']=s.groupby('team').goal.sum()/n; a['ga']=s.groupby('opp').goal.sum()/n; return a.fillna(0).rename_axis('team').reset_index().assign(season=y),j
S={y:saison(y) for y in TOUS}; E=pd.concat([S[y][0] for y in TOUS],ignore_index=True); E['fr']=E.team.replace({53:59,68:59}); E['ax']=E.jo+E.an; E['att']=E.jo+E.an+E.tir+E.tan; E['df']=E.jd+E.dn
print(f'minutes sans note (recrues) {E.sans.mean():.1%}'); ce=lambda f,c:f[c]-f.groupby('season')[c].transform('mean')
def ols(f,y,X,s=1): Z=np.column_stack([ce(f,c) for c in X]); return np.linalg.lstsq(Z,s*ce(f,y).values,rcond=None)[0]
def boot(f,fn,n=1000):
    gr=[g_ for _,g_ in f.groupby('fr')]; o=[]
    for _ in range(n): o.append(fn(pd.concat([gr[i] for i in rng.integers(0,len(gr),len(gr))],ignore_index=True)))
    return np.percentile(np.array(o),[2.5,97.5],axis=0)
print('\nA. LA DEFENSE EST-ELLE SOUS-EVALUEE ? (pente 1 = bonne echelle)'); f=E[E.season.isin(LUS)]
for nom_,yo,yd,X in(('chances (critere)','xgf','xga',('ax','df')),('vrais buts','gf','ga',('att','df'))):
    fn=lambda f:(lambda a,d:(a,d,d/a))(ols(f,yo,[X[0],'pun'])[0],ols(f,yd,[X[1],'pun'],-1)[0]); r=fn(f); b=boot(f,fn); print(f'{nom_:18s} n={len(f)} '+' | '.join(f'{k} {v:.2f} [{l:.2f};{h:.2f}]' for k,v,l,h in zip(('attaque','defense','rapport'),r,*b)))
fn=lambda f:ols(f,'xga',['jd','dn','pun'],-1); r=fn(f); b=boot(f,fn); print('defense separee   : '+' | '.join(f'{k} {v:.2f} [{l:.2f};{h:.2f}]' for k,v,l,h in zip(('5 contre 5','desavantage num.','punitions'),r,*b)))
f=f.assign(re_att=f.ax-f.ch_att,re_def=f.df-f.ch_def); fn=lambda f:np.r_[ols(f,'xgf',['re_att','ch_att','pun'])[:2],ols(f,'xga',['re_def','ch_def','pun'],-1)[:2]]; r=fn(f); b=boot(f,fn); print('restes / arrives  : '+' | '.join(f'{k} {v:.2f} [{l:.2f};{h:.2f}]' for k,v,l,h in zip(('attaque restes','attaque arrives','defense restes','defense arrives'),r,*b)))
f=E[E.season.isin(LUS)]; f=f.assign(tot=f.att+f.df+f.pun,dg=f.gf-f.ga,dx=f.xgf-f.xga); c=lambda a,b:ce(f,a).corr(ce(f,b)); print(f"liens equipes : attaque-buts pour {c('att','gf'):.2f} | defense-chances contre {-c('df','xga'):.2f} | defense-buts contre {-c('df','ga'):.2f} | total-diff. de buts {c('tot','dg'):.2f} | total-diff. de chances {c('tot','dx'):.2f}"); print(f"gardiens : part des ecarts de buts contre non expliquee par les chances contre {1-c('xga','ga')**2:.0%}")
print('\nB. JOUEURS SANS NOMS (lien avec la vraie production par 60 min, saison suivante)'); N7=pd.DataFrame({k:P.pos(k,[y-1 for y in TOUS]) for k in P.CASES}); Z=pd.concat([N7,V[['jo','jd','finition','an','dn','pun']].add_prefix('v_')],axis=1); cols=list(Z); Z['isD']=D.isD;
for c in cols: Z[c+'_D']=Z[c]*Z.isD
SEL=(D.gp>=20)&(D.n_toi>12000)&D.tal.notna()&Z.notna().all(axis=1); TA={}
for k,y in dict(buts=D.n_G,passes=D.n_A1+D.n_A2,points=D.n_G+D.n_A1+D.n_A2).items():
    y=y*3600/D.n_toi; a_=pd.Series(np.nan,D.index); b_=a_.copy()
    for t in LUS:
        # les cases n'existent qu'a partir de la 1re saison recreee : apprentissage sur les saisons precedentes disponibles
        for o_,XX in((a_,Z),(b_,D[BOX])):
            tr=SEL&(D.season+1<t)&D.season.isin([q-1 for q in TOUS])&y.notna(); te=(D.season+1==t)&D.tal.notna()&Z.notna().all(axis=1)
            if tr.sum()>300: o_[te]=mk().fit(XX[tr],y[tr],ridgecv__sample_weight=D.n_toi[tr]).predict(XX[te])
    TA[k]=a_; m=SEL&a_.notna()&y.notna(); h=[D.season[m],D.isD[m]]; q=lambda s:s[m]-s[m].groupby(h).transform('mean'); w=D.n_toi[m]; print(f'{k:7s} n={m.sum()} notes seulement {wr(q(a_).values,q(y).values,w.values):.3f} | vraies stats + age {wr(q(b_).values,q(y).values,w.values):.3f} | positions ensemble : notes {wr(a_[m].values,y[m].values,w.values):.3f}, stats {wr(b_[m].values,y[m].values,w.values):.3f}')
print('\nC. SAISONS SIMULEES'); NS=1000; RES=[]; PJ=[]
def pts(y):
    m=pd.read_parquet(MV/f'matchs_{y}.parquet'); hw=m.hs>m.as_; ot=m.fin!='REG'; h=np.where(hw,2,np.where(ot,1,0)); a=np.where(~hw,2,np.where(ot,1,0)); t=pd.concat([pd.DataFrame(dict(t=m.H,p=h)),pd.DataFrame(dict(t=m.A,p=a))]).groupby('t').p.agg(['sum','size']); return m,82*t['sum']/t['size']
for t in LUS:
    pr_=E[E.season<t]
    if len(pr_)<30: continue
    b1=ols(pr_,'gf',['att','pun']); b2=ols(pr_,'ga',['df','pun'],-1); e=E[E.season==t].set_index('team'); d_=lambda c:e[c]-e[c].mean(); of=b1[0]*d_('att')+b1[1]*d_('pun'); de=b2[0]*d_('df')+b2[1]*d_('pun'); m0,p0=pts(t-1); m,p1=pts(t); mu=x[x.season==t-1].goal.sum()/m0.game.nunique()/2; hm=(m0.hs-m0.as_).mean()/2
    lh=np.clip(mu+hm+of.reindex(m.H).values-de.reindex(m.A).values,.8,None); la=np.clip(mu-hm+of.reindex(m.A).values-de.reindex(m.H).values,.8,None); gh=rng.poisson(lh,(NS,len(m))); ga=rng.poisson(la,(NS,len(m))); eg=gh==ga; hw=np.where(eg,rng.random(gh.shape)<.5,gh>ga); ph=np.where(hw,2,np.where(eg,1,0)); pa=np.where(~hw,2,np.where(eg,1,0)); T_=sorted(p1.index); I={k:i for i,k in enumerate(T_)}; W=np.zeros((NS,len(T_))); nm_=np.zeros(len(T_)); H_,A_=m.H.map(I).values,m.A.map(I).values
    for i in range(len(m)): W[:,H_[i]]+=ph[:,i]; W[:,A_[i]]+=pa[:,i]; nm_[H_[i]]+=1; nm_[A_[i]]+=1
    W=W*82/nm_; v=p1.reindex(T_).values; s_=W.mean(0); p0=p0.rename({53:59}) if 59 in T_ and 53 in p0.index else p0; p0=p0.rename({59:68}) if 68 in T_ and 59 in p0.index else p0; av=p0.reindex(T_); av=(p0.mean()+.5*(av-p0.mean())).fillna(p0.mean()).values; adj=v.mean()-av.mean(); lo,hi=np.percentile(W,[10,90],axis=0)
    RES.append(dict(saison=t,cor_notes=np.corrcoef(s_,v)[0,1],cor_avant=np.corrcoef(av,v)[0,1],err_notes=np.abs(s_-v).mean(),err_avant=np.abs(av+adj-v).mean(),err_egales=np.abs(v.mean()-v).mean(),ecart_simule=W.std(1).mean(),ecart_vrai=v.std(),dans_80=((v>=lo)&(v<=hi)).mean()))
    j=S[t][1].groupby('pid').agg(gp=('game','size'),toi=('toi','sum'),G=('G','sum'),A1=('A1','sum'),A2=('A2','sum')).query('gp>=40'); i_=D[D.season==t-1].reset_index().set_index('pid')['index']; j=j[j.index.isin(i_.index)]; r=lambda k:TA[k].reindex(i_.reindex(j.index).values).values; rg,ra=r('buts'),r('passes'); ok=~np.isnan(rg); j,rg,ra=j[ok],rg[ok].clip(0),ra[ok].clip(0)
    if len(j)<100: continue
    k=82/j.gp.values; g_=rng.poisson(rg*j.toi.values/3600,(300,len(j)))*k; a_=rng.poisson(ra*j.toi.values/3600,(300,len(j)))*k; q_=g_+a_; G_,Q_=j.G.values*k,(j.G+j.A1+j.A2).values*k
    PJ.append(dict(saison=t,n=len(j),meilleur_pts_sim=q_.max(1).mean(),meilleur_pts_vrai=Q_.max(),pts90_sim=(q_>=90).sum(1).mean(),pts90_vrai=(Q_>=90).sum(),buts40_sim=(g_>=40).sum(1).mean(),buts40_vrai=(G_>=40).sum(),ecart_sim=q_.std(1).mean(),ecart_vrai=Q_.std(),cor=np.corrcoef(q_.mean(0),Q_)[0,1]))
for L in(RES,PJ):
    if L: o=pd.DataFrame(L).set_index('saison'); o.loc['moyenne']=o.mean(); print(o.round(2).T.to_string())
