"""(d) maillon faible ou vedette ? Notes connues AVANT la saison (jamais la saison jouee). Trois niveaux : presence a 5 contre 5, match, equipe-saison.
maillon.py seg <y> : fabrique les segments ; maillon.py juge"""
import sys,pathlib,numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore'); R0=pathlib.Path(__file__).resolve().parent.parent.parent; L=R0/'lab'; O=L/'revolution_v1/ligue'
N=pd.read_parquet(O/'notes.parquet'); N['cible']=N.season+1; FR={53:59,68:59}
def note(y):
    n=N[N.cible==y].set_index('pid')[['isD','jo_n','jd_n','tir','toi_ev_m']]; q=N[(N.cible==y)&(N.gp>=1)].groupby('isD')[['jo_n','jd_n','tir','toi_ev_m']].quantile(.25); return n,q
if sys.argv[1]=='seg':
    y=int(sys.argv[2]); n,q=note(y); m=pd.read_parquet(L/f'match_v3/matchs_{y}.parquet'); m=m[m.game//10000%100==2]; HO=dict(zip(m.game,m.H)); j=pd.read_parquet(L/f'xg_v2/jm_{y}.parquet',columns=['pid','pos']).drop_duplicates('pid').set_index('pid').pos
    p=pd.read_parquet(L/f'revolution_v1/pr_{y}.parquet',columns=['game','team','pid','G','a','b']); p=p[p.game.isin(HO)&(p.b>p.a)]
    x=pd.read_parquet(L/'xg_v2/xg_final.parquet',columns=['season','game','t','team','goal','xg_cal','en']); x=x[(x.season==y)&x.game.isin(HO)]; XG={g:d for g,d in x.groupby('game')}; pid=np.sort(p.pid.unique()); isD=(pd.Series(pid).map(j)=='D').astype(int).values
    V=np.column_stack([pd.Series(pid).map(n[c]).fillna(pd.Series(isD).map(q[c])).values for c in('jo_n','jd_n')]); out=[]
    for g,d in p.groupby('game'):
        if g not in XG: continue
        a,b=d.a.values,d.b.values; bd=np.unique(np.r_[a,b]); s0,s1=np.searchsorted(bd,a),np.searchsorted(bd,b); h=(d.team.values==HO[g]); G=d.G.values.astype(bool); u,iu=np.unique(d.pid.values,return_inverse=True); W=np.zeros((len(u),len(bd)+1)); np.add.at(W,(iu,s0),1); np.add.at(W,(iu,s1),-1); W=W.cumsum(1)[:,:len(bd)-1]>0; uh=np.zeros(len(u),bool); uh[iu]=h; ug=np.zeros(len(u),bool); ug[iu]=G
        ok=(W[uh&~ug].sum(0)==5)&(W[~uh&~ug].sum(0)==5)&(W[uh&ug].sum(0)==1)&(W[~uh&ug].sum(0)==1); k=np.flatnonzero(ok)
        if len(k)<20: continue
        v=V[np.searchsorted(pid,u)]; dd=isD[np.searchsorted(pid,u)]; e=XG[g]; et=e.t.values; sg=np.searchsorted(bd,et,side='left')-1; eh=(e.team.values==HO[g]); r=[]
        go=e.goal.values.astype(bool); sc=np.array([np.sum(go&eh&(et<=bd[i]))-np.sum(go&~eh&(et<=bd[i])) for i in k])
        Q=[]
        for M_ in(uh&~ug,~uh&~ug):
            idx=np.argsort(~W[M_][:,k],axis=0,kind='stable')[:5]; vv=v[M_][idx]; Q+=[vv.sum(1-1),vv.max(0),vv.min(0)]            # somme, meilleur, pire ; colonnes (jo,jd)
        y4=[np.bincount(np.clip(sg[c],0,len(bd)-1),w[c],len(bd))[k] for c,w in((eh,e.xg_cal.values),(~eh,e.xg_cal.values),(eh,e.goal.values),(~eh,e.goal.values))]
        out.append(np.column_stack([np.full(len(k),g),np.full(len(k),HO[g]),(bd[k+1]-bd[k]),sc]+y4+Q))
    c=['game','H','dur','sc','xh','xa','gh','ga']+[f'{s}_{k}_{w}' for s in('h','a') for k in('som','max','min') for w in('o','d')]; f=pd.DataFrame(np.vstack(out),columns=c).astype('float32'); f['game']=f.game.astype(int) if False else np.vstack(out)[:,0].astype(int); f['A']=f.game.map(dict(zip(m.game,m.A))); f['season']=y; f.to_parquet(O/f'seg_{y}.parquet'); print(y,len(f),'segments, minutes 5c5 par match',round(f.dur.sum()/60/f.game.nunique(),1),'xG par 60',round(3600*(f.xh+f.xa).sum()/f.dur.sum()/2,2)); sys.exit()
rng=np.random.default_rng(11); S=pd.concat([pd.read_parquet(O/f'seg_{y}.parquet') for y in range(2016,2021)],ignore_index=True)
fa=lambda s:s.replace(FR).values.astype(int); U=np.unique(np.r_[fa(S.H),fa(S.A)]); K=len(U)
def poids(h,a,n=600):                                                       # tirage de franchises : poids = multiplicite(locale) x multiplicite(visiteuse)
    for _ in range(n): c=np.bincount(rng.integers(0,K,K),minlength=K); yield c[h]*c[a]
def normal(X,y,w,cle): # equations normales par paire de franchises
    P=X.shape[1]; Z=np.column_stack([X,y]); o=np.zeros((K*K,P+1,P+1));
    for i in range(P+1):
        for k in range(i,P+1): o[:,i,k]=np.bincount(cle,Z[:,i]*Z[:,k]*w,K*K); o[:,k,i]=o[:,i,k]
    return o
def ic(A,fn,nb=800):
    P=A.shape[1]-1; fit=lambda T:np.linalg.solve(T[:P,:P]+1e-9*np.eye(P),T[:P,P]); hh,aa=np.divmod(np.arange(K*K),K); r=fn(fit(A.sum(0))); b=[fn(fit(np.tensordot(w,A,1))) for w in poids(hh,aa,nb)]; return np.array(r),np.nanpercentile(b,[2.5,97.5],axis=0)
print('SEGMENTS 5 contre 5 :',len(S),'| presence : xG (ou buts) de l\'attaque par heure = somme des 5 attaquants-notes + le meilleur + le pire, et pareil pour les 5 qui defendent')
h,a=np.searchsorted(U,fa(S.H)),np.searchsorted(U,fa(S.A)); w=np.r_[S.dur,S.dur].astype(float); cle=np.r_[h*K+a,h*K+a]; sc=np.r_[S.sc,-S.sc].clip(-3,3); se=np.r_[S.season,S.season]
D=lambda c1,c2:np.r_[S[c1],S[c2]].astype(float); base=[(se==y)*1. for y in range(2016,2021)]+[np.r_[np.ones(len(S)),np.zeros(len(S))]]+[(sc==k)*1. for k in(-3,-2,-1,1,2,3)]; nb=len(base)
X=np.column_stack(base+[D('h_som_o','a_som_o'),D('h_max_o','a_max_o'),D('h_min_o','a_min_o'),D('a_som_d','h_som_d'),D('a_max_d','h_max_d'),D('a_min_d','h_min_d')])
for nm,c in(('xG',('xh','xa')),('buts',('gh','ga'))):
    y=3600*D(*c)/w; A=normal(X,y,w,cle); r,b=ic(A,lambda k:np.r_[k[nb:],k[nb+2]-k[nb+1],-(k[nb+5]-k[nb+4])]); n8=['att somme','att meilleur','att pire','def somme','def meilleur','def pire','ATT pire-meilleur','DEF pire-meilleur (+ = maillon faible)']; print(nm,' | '.join(f'{q} {v:+.2f} [{l:+.2f};{u:+.2f}]' for q,v,l,u in zip(n8,r,*b)))
    lin=[i for i in range(X.shape[1]) if i<nb or i in(nb,nb+3)]; ll=lin+[X.shape[1]]; r,b=ic(A[:,ll][:,:,ll],lambda k:k[nb:]); print('   loi lineaire : attaque %.2f [%.2f;%.2f] defense %.2f [%.2f;%.2f] (attendu +1 et -1 si la note est juste)'%(r[0],b[0][0],b[1][0],r[1],b[0][1],b[1][1]))
# niveau match et equipe : alignement habille, poids = glace de la saison d'avant
R=[]
for y in range(2016,2021):
    n,q=note(y); j=pd.read_parquet(L/f'xg_v2/jm_{y}.parquet'); j=j[(j.pos!='G')&(j.game//10000%100==2)][['game','team','pid','pos']]; j['isD']=(j.pos=='D')*1; j=j.merge(n.drop(columns='isD'),left_on='pid',right_index=True,how='left')
    for c in('jo_n','jd_n','tir','toi_ev_m'): j[c]=j[c].fillna(j.isD.map(q[c]))
    j['nt']=j.jo_n+j.jd_n+j.tir; j['tw']=j.toi_ev_m/j.groupby(['game','team','isD']).toi_ev_m.transform('sum')*np.where(j.isD==1,2,3); j['rk']=j.groupby(['game','team','isD']).nt.rank(method='first',ascending=False); j['nb']=j.groupby(['game','team','isD']).nt.transform('size'); j['top']=np.where(j.isD==1,j.rk<=2,j.rk<=3); j['bas']=np.where(j.isD==1,j.rk>j.nb-2,j.rk>j.nb-3)
    j['tn']=j.tw*j.nt; g=j.groupby(['game','team']); t=pd.DataFrame(dict(lin=g.tn.sum())); t['vedettes']=j[j.top].groupby(['game','team']).nt.sum(); t['maillons']=j[j.bas].groupby(['game','team']).nt.sum(); j['v2']=j.tw*(j.nt-(j.tn.groupby([j.game,j.team]).transform('sum')/5))**2; t['desequilibre']=j.groupby(['game','team']).v2.sum()**.5; R.append(t.reset_index())
R=pd.concat(R); M=pd.read_parquet(O/'matchs_equipe.parquet'); M=M[M.season>=2016].merge(R,on=['game','team']); f=M[M.dom==1].merge(M[M.dom==0][['game','lin','vedettes','maillons','desequilibre']],on='game',suffixes=('','_a')); V=['lin','vedettes','maillons','desequilibre']
for c in V: f['d_'+c]=f[c]-f[c+'_a']
f['dg']=f.gf-f.ga; f['dx']=f.xgf-f.xga; h,a=np.searchsorted(U,fa(f.team)),np.searchsorted(U,fa(f.opp)); hyp={'vedettes':['d_lin','d_vedettes'],'maillons faibles':['d_lin','d_maillons'],'desequilibre':['d_lin','d_desequilibre']}
def loso(X,y):
    p=np.zeros(len(f)); Z=np.column_stack([np.ones(len(f)),f[X]]); v=f[y].values
    for s in range(2016,2021): t=(f.season!=s).values; p[~t]=Z[~t]@np.linalg.lstsq(Z[t],v[t],rcond=None)[0]
    return p
def wc(x,y,w): x=x-np.average(x,weights=w); y=y-np.average(y,weights=w); return (w*x*y).sum()/np.sqrt((w*x*x).sum()*(w*y*y).sum())
print('\nMATCHS n =',len(f),'(prevision hors saison)')
for y in('dx','dg'):
    v=f[y].values; b=loso(['d_lin'],y); W=list(poids(h,a,400)); o=np.ones(len(f)); print(y,f'lineaire : lien {wc(b,v,o):.4f}')
    for k,X_ in hyp.items():
        q=loso(X_,y); z=np.column_stack([np.ones(len(f)),f[X_]/f[X_].std().values]); cf=lambda w:np.linalg.lstsq(z*w[:,None]**.5,v*w**.5,rcond=None)[0]; bb=[(wc(q,v,w)-wc(b,v,w),cf(w)[2]) for w in W]; e=np.percentile(bb,[2.5,97.5],axis=0); print(f'   + {k:17s} gain de lien {wc(q,v,o)-wc(b,v,o):+.4f} [{e[0][0]:+.4f};{e[1][0]:+.4f}] | poids pour 1 ecart type {cf(o)[2]:+.3f} [{e[0][1]:+.3f};{e[1][1]:+.3f}] (lineaire {cf(o)[1]:+.3f}) saisons {sum(wc(q[i],v[i],o[i])>wc(b[i],v[i],o[i]) for i in[(f.season==s).values for s in range(2016,2021)])}/5')
F=pd.read_parquet(O/'analyse.parquet').merge(M.groupby(['season','team'])[V].mean().reset_index(),on=['season','team']); fr=[np.flatnonzero(F.fr==k) for k in F.fr.unique()]; Bt=[np.concatenate([fr[i] for i in rng.integers(0,len(fr),len(fr))]) for _ in range(1000)]
for c in V: F[c]-=F.groupby('season')[c].transform('mean')
v=F.P.values; print('\nEQUIPES n =',len(F))
def lo(X):
    p=np.zeros(len(F)); Z=F[X].values
    for s in range(2016,2021): t=(F.season!=s).values; p[~t]=Z[~t]@np.linalg.lstsq(Z[t],v[t],rcond=None)[0]
    return p
b=lo(['no_nr'])
for c in V[1:]: q=lo(['no_nr',c]); d=np.abs(v-q)-np.abs(v-b); e=np.percentile([d[i].mean() for i in Bt],[2.5,97.5]); print(f'   notes glace reelle erreur {np.abs(v-b).mean():.2f} + {c:13s} {d.mean():+.2f} points [{e[0]:+.2f};{e[1]:+.2f}] saisons {sum(d[F.season==s].mean()<0 for s in range(2016,2021))}/5')
