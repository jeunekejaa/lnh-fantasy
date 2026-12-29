"""Etape 1 : reproduit final.py (recette 'revolution') pour defense et attaque, saisons 2016-2026, et ajoute les variantes qui demandent de refaire les modeles :
 c) entrees agregees sur 3 saisons (66/25/9 x temps de jeu) ; d) + talent isole (RAPM d'une saison, sans equipe, retarde : connu a la fin de la saison).
Chronologie stricte : la saison s est predite par des modeles entraines sur les lignes de saisons < s (dont la cible, saison suivante, est <= s).
Sortie : preds.parquet (une colonne par recette et cible). Lancer : OMP_NUM_THREADS=1 nice -n 15 python base_calc.py"""
import sys,pathlib,json,time; import pandas as pd
_rp=pd.read_parquet
def _stub(p,*a,**k):                       # penalites (match_v3/pen) absentes de la reconstruction : ne servent qu'a la cible 'discipline', inutile ici
    if 'pen_' in str(p): return pd.DataFrame(columns=['drw','com'])
    return _rp(p,*a,**k)
pd.read_parquet=_stub
sys.path.insert(0,'/home/claude/hl/revolution_v1'); from banc import *; from banc import _col; import lightgbm as lgb
pd.read_parquet=_rp; t0=time.time(); O=pathlib.Path(__file__).resolve().parent
t=pd.read_parquet(R0/'lab/revolution_v1/synthese/table.parquet'); NV=['t_def','t_off','iso_sortie','iso_terr','iso_retient','h_etat_laisse_centre','h_herit_net10']+[c for c in t if c.startswith('f_fut_g')]+['c_etouffe_tirs','c_etouffe_xg','c_etouffe_qual','c_etouffe_vedettes','c_mult_tirs','c_mult_xg','c_mult_qual']
YR=range(2016,2027); X2=pd.concat([XT]+[_col(t[c]).rename('n_'+c) for c in NV],axis=1); CH=json.loads((R0/'situations_v1/choix_familles.json').read_text()); rk=lambda s:s.groupby(g).transform(lambda q:(q-q.mean())/q.std()); W_={k:list(v) for k,v in CASES.items()}
ix={(p,s):i for i,(p,s) in enumerate(zip(D.pid,D.season))}
def lag(v,k): j=np.array([ix.get((p,s-k),-1) for p,s in zip(D.pid,D.season)]); a=np.asarray(v,float); return pd.Series(np.where(j>=0,a[np.maximum(j,0)],np.nan),D.index)
L=(.66,.25,.09); tj=D.ctoi.astype(float)                                      # temps de jeu de la saison elle-meme
def mix(v,lam=L,tw=True):
    num=0; den=0
    for k,l in enumerate(lam):
        x=lag(v,k); ww=l*(lag(tj,k).fillna(0) if tw else 1.)*x.notna(); num=num+ww*x.fillna(0); den=den+ww
    return num/den.replace(0,np.nan)
# entrees agregees (variante c) : chaque colonne de X2 melangee sur 3 saisons
X3=X2.copy(); num_cols=[c for c in X2 if c!='isD']
J=[np.array([ix.get((p,s-k),-1) for p,s in zip(D.pid,D.season)]) for k in range(3)]; tja=tj.values
num=np.zeros((len(D),len(num_cols))); den=np.zeros(len(D)); A=X2[num_cols].values
for k,l in enumerate(L): ok_=J[k]>=0; ww=np.where(ok_,l*tja[np.maximum(J[k],0)],0.); num+=ww[:,None]*A[np.maximum(J[k],0)]*ok_[:,None]; den+=ww
X3[num_cols]=num/den[:,None]
# talent isole (variante d) : RAPM d'UNE saison (joueurs + adversaires, cible du banc). RAPM de la saison s = n_sd de la ligne (pid, s-1), connu a la fin de s.
out=pd.DataFrame(dict(pid=D.pid,season=D.season,isD=D.isD,team=D.team,n_team=D.n_team,ctoi=tj,n_d5=D.n_d5))
for nm,col in(('sd','n_sd'),('so','n_so')):
    R=[lag(D[col],k+1) for k in range(3)]; Wd=[lag(D.n_d5,k+1) for k in range(3)]
    for k in range(3): out[f'r{nm}{k}']=R[k]
    nu=sum(l*w_.fillna(0)*r.fillna(0) for l,w_,r in zip(L,Wd,R)); de=sum(l*w_.fillna(0)*r.notna() for l,w_,r in zip(L,Wd,R)); out[f'r{nm}3']=nu/(de+L[0]*30000)   # ramene vers 0 (~8 matchs de 5c5)
XI=pd.concat([X2]+[_col(pd.Series(out[f'r{nm}{k}'].fillna(0).values,key)).rename(f'iso_{nm}{k}') for nm in('sd','so') for k in(0,1,2,3)]+[pd.Series(out[f'rsd0'].notna()*1.,D.index).rename('iso_vu')],axis=1)
def modeles(Z,ok,yc,w,tag):
    r=pd.Series(np.nan,D.index); a_=r.copy()
    for s in YR:
        for d in(0,1): tr=ok&(D.season<s)&(D.isD==d); te=(D.season==s)&(D.isD==d); r[te]=mk().fit(Z[tr],yc[tr],ridgecv__sample_weight=w[tr]/w[tr].mean()).predict(Z[te])
        tr=ok&(D.season<s); te=D.season==s; a_[te]=lgb.LGBMRegressor(n_estimators=250,learning_rate=.03,num_leaves=8,min_child_samples=80,subsample=.7,subsample_freq=1,colsample_bytree=.4,reg_lambda=20,verbose=-1,n_jobs=1,random_state=1).fit(Z[tr],yc[tr]/yc[tr].std(),sample_weight=w[tr]/w[tr].mean()).predict(Z[te])
    print(tag,f'{time.time()-t0:.0f}s',flush=True); return r,a_
for k in('defense','attaque'):
    y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(g).transform('mean')
    out[f'y_{k}']=y; out[f'w_{k}']=w; out[f'ok_{k}']=ok
    out[f'act_{k}']=pos(k,YR); CASES[k]=W_[k]+[a for a,_ in CH[k]]; [SENS[k].__setitem__(a,s) for a,s in CH[k]]; fa=pos(k,YR); CASES[k]=W_[k]; out[f'fa_{k}']=fa
    r,a_=modeles(X2,ok,yc,w,k+' revolution'); out[f'r_{k}']=r; out[f'a_{k}']=a_; out[f'rev_{k}']=rk(fa)+rk(r)+rk(a_)
    r,a_=modeles(X3,ok,yc,w,k+' entrees 3 ans'); out[f'c_{k}']=rk(mix(fa))+rk(r)+rk(a_)
    r,a_=modeles(XI,ok,yc,w,k+' + talent isole'); out[f'd_{k}']=rk(fa)+rk(r)+rk(a_); out[f'dr_{k}']=r; out[f'da_{k}']=a_
out.to_parquet(O/'preds.parquet'); print('fini',f'{time.time()-t0:.0f}s')
