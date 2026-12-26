"""Projection du total de saison : rythme (buts, passes) x matchs a jouer, avec fourchette calibree.
Reglages choisis sur 2017-2019 ; lecture 2021-2025. Usage : saison.py dev|conf|2026"""
import sys,numpy as np,pandas as pd,lightgbm as lgb; from concurrent.futures import ThreadPoolExecutor; from paths import *
MODE=sys.argv[1]; T={'dev':[2017,2018,2019],'conf':[2021,2022,2023,2024,2025],'2026':[2026]}[MODE]
D=pd.read_parquet(OUT/'etat.parquet'); D=D[~((D.season==2019)&(D.n==4))|(D.season!=2019)].reset_index(drop=True)
CB=['G','A1','A2','toi','toi_ev','toi_pp','sog','fen']; XB=['ix','xpp','gpp']
def cols(b): return [f'{p}{c}_m' for p in('c_','p1_','p2_') for c in b]+[f'l_{c}' for c in b]+[f'w_{c}' for c in b]
MISC=['c_gp','p1_gp','p2_gp','wt','n','isD','niv','age','car']; IMP=['ev_o0','ev_d0','pp_o0','eqx','mult','w_fin']
SETS={'sans xG':cols(CB)+MISC,'complet':cols(CB+XB)+MISC+IMP}
FN=['pres','pres10','abs','p1_pres','p2_pres','c_gp','tj','reste','age','car','isD','c_toi_m','l_toi','w_toi','w_G','n']
def fit(tr,te,F,y,k):
    ok=tr.yN>0; a=tr[ok]; P=dict(objective='poisson',learning_rate=.03,num_leaves=12,min_child_samples=150,feature_fraction=.35,bagging_fraction=.7,bagging_freq=1,lambda_l2=30,verbose=-1,num_threads=2,seed=k)
    return lgb.train(P,lgb.Dataset(a[F],a[y]/a.yN,weight=a.yN),300).predict(te[F])
def fitN(tr,te,k):
    P=dict(objective='cross_entropy',learning_rate=.03,num_leaves=12,min_child_samples=150,feature_fraction=.6,bagging_fraction=.7,bagging_freq=1,lambda_l2=30,verbose=-1,num_threads=2,seed=k); r=tr.reste.clip(lower=1); return lgb.train(P,lgb.Dataset(tr[FN],(tr.yN/r).clip(0,1),weight=r/40),300).predict(te[FN])
jobs=[(s,v,y,k) for s in T for v in SETS for y in('yG','yA') for k in range(3)]+[(s,'N','N',k) for s in T for k in range(3)]
def run(j):
    s,v,y,k=j; tr,te=D[D.season<s],D[D.season==s]; tr=tr[~((tr.season==2019)&(tr.n==4))]; return j,te.index,(fitN(tr,te,k) if v=='N' else fit(tr,te,SETS[v],y,k))
for c in['pN']+[f'{v}|{y}' for v in SETS for y in('yG','yA')]: D[c]=0.
with ThreadPoolExecutor(4) as ex:
    for (s,v,y,k),i,p in ex.map(run,jobs): D.loc[i,'pN' if v=='N' else f'{v}|{y}']+=p/3
E=D[D.season.isin(T)&(D.reste>0)].copy(); E['eN']=E.pN*E.reste
rng=np.random.default_rng(7); u,inv=np.unique(E.pid,return_inverse=True); NN=np.bincount(inv); B=[rng.integers(0,len(NN),len(NN)) for _ in range(500)]
def ic(v): s=np.bincount(inv,v); return np.percentile([s[b].sum()/NN[b].sum() for b in B],[2.5,97.5])
def simu(z,al,rho,n=4000,seed=0):
    r=np.random.default_rng(seed); m=z.pN.clip(.01,.985).values[:,None]; c=(1-rho)/rho; q=r.beta(m*c,(1-m)*c,(len(z),n)); N=r.binomial(z.reste.astype(int).values[:,None],q); g=r.gamma(al,1/al,(len(z),n)); h=r.gamma(al*2,1/(al*2),(len(z),n))
    G=r.poisson(N*z['complet|yG'].values[:,None]*g); A=r.poisson(N*z['complet|yA'].values[:,None]*h*np.sqrt(g)); return G,A,N
if MODE!='2026':
    yG,yA,yP=E.yG.values,E.yA.values,(E.yG+E.yA).values
    base={'rythme actuel':(E.c_G_m*E.reste*E.pres,(E.c_A1_m+E.c_A2_m)*E.reste*E.pres),'moyenne ponderee 3 ans':(E.w_G*E.eN,(E.w_A1+E.w_A2)*E.eN),'modele sans xG':(E['sans xG|yG']*E.eN,E['sans xG|yA']*E.eN),'MODELE COMPLET':(E['complet|yG']*E.eN,E['complet|yA']*E.eN)}
    ref=[np.abs(base['modele sans xG'][0]-yG).values,np.abs(sum(base['modele sans xG'])-yP).values]
    for sel,nm in((np.ones(len(E),bool),'tous'),((E.w_G*82>=20).values,'marqueurs de 20+ buts/saison')):
        print(f'== {MODE} {nm} : {sel.sum()} projections, erreur moyenne sur le total de saison')
        for k,(g,a) in base.items(): eg=np.abs(g-yG).values; ep=np.abs(g+a-yP).values; print(f'  {k:24s} buts {eg[sel].mean():.3f} points {ep[sel].mean():.3f} biais buts {(g-yG)[sel].mean():+.2f} points {(g+a-yP)[sel].mean():+.2f}'+(f' | vs sans xG buts {(eg-ref[0]).mean():+.4f} [{ic(eg-ref[0])[0]:+.4f};{ic(eg-ref[0])[1]:+.4f}] points {(ep-ref[1]).mean():+.4f} [{ic(ep-ref[1])[0]:+.4f};{ic(ep-ref[1])[1]:+.4f}]' if sel.all() else ''))
    print('erreur buts, marqueurs 20+, selon la date :',{n:round(float(np.abs(base['MODELE COMPLET'][0]-yG)[(E.n==n)&(E.w_G*82>=20)].mean()),2) for n in range(5)},'(1 nov, 1 dec, 22 dec, 20 jan, 1 mars)')
    print('si on connaissait les matchs joues : buts',round(float(np.abs(E['complet|yG']*E.yN-yG)[E.w_G*82>=20].mean()),3))
    for al,rho in(((40,.15),(20,.15),(12,.15),(20,.25),(12,.25),(20,.35)) if MODE=='dev' else ((float(sys.argv[2]),float(sys.argv[3])),)):
        G,A,N=simu(E,al,rho); r=np.random.default_rng(1); o=[]
        for S_,y in((G,yG),(G+A,yP)):
            pit=((S_<y[:,None]).mean(1)+r.random(len(y))*(S_==y[:,None]).mean(1)); o+= [np.mean((pit>.1)&(pit<.9)),np.mean((pit>.25)&(pit<.75))]; s2=(E.w_G*82>=20).values; o.append(np.mean((pit[s2]>.1)&(pit[s2]<.9)))
        print(f'alpha {al} rho {rho} : couverture BUTS 80%->{o[0]:.3f} 50%->{o[1]:.3f} (20+ : {o[2]:.3f}) | POINTS 80%->{o[3]:.3f} 50%->{o[4]:.3f} (20+ : {o[5]:.3f})')
else:
    al,rho=float(sys.argv[2]),float(sys.argv[3]); G,A,N=simu(E,al,rho,20000); g=G+E.c_G.values[:,None]; p=g+A+(E.c_A1+E.c_A2).values[:,None]; q=lambda x,k:np.percentile(x,k,axis=1); nm=pd.read_csv(ROOT/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid')
    O=pd.DataFrame(dict(joueur=E.pid.map(nm.joueur),equipe=E.pid.map(nm.equipe),pid=E.pid,mj=E.c_gp,buts=E.c_G,points=E.c_G+E.c_A1+E.c_A2,matchs_fin=(E.c_gp+E.eN).round(0),B_prevu=g.mean(1).round(1),B_bas=q(g,10),B_haut=q(g,90),PTS_prevu=p.mean(1).round(1),PTS_bas=q(p,10),PTS_haut=q(p,90),P_40=(g>=40).mean(1).round(3),P_50=(g>=50).mean(1).round(3),P_100pts=(p>=100).mean(1).round(3),P_Richard=0.,P_ArtRoss=0.,abs=E['abs']))
    O['P_Richard']=(np.bincount((g+np.random.default_rng(3).random(g.shape)*.9).argmax(0),minlength=len(E))/g.shape[1]).round(3); O['P_ArtRoss']=(np.bincount((p+g/1000).argmax(0),minlength=len(E))/g.shape[1]).round(3); O=O.sort_values('B_prevu',ascending=False); O.to_csv(ROOT/'donnees_xg/projection_2026-27.csv',index=False,encoding='utf-8-sig'); c=[k for k in O if k not in('pid','equipe')]
    print(O.head(12)[c].to_string(index=False)); print(O.sort_values('PTS_prevu',ascending=False).head(8)[['joueur','mj','points','PTS_prevu','PTS_bas','PTS_haut','P_ArtRoss']].to_string(index=False)); i=(E.pid.map(nm.joueur)=='Cole Caufield').values; print(O[O.joueur=='Cole Caufield'].T.to_string()); x=g[i][0]; print('Caufield : exactement 52',(x==52).mean(),'| mode',np.bincount(x.astype(int)).argmax(),'P du mode',(x==np.bincount(x.astype(int)).argmax()).mean().round(3),'|',{k:round(float((x>=k).mean()),3) for k in(25,30,35,40,45,50)})
