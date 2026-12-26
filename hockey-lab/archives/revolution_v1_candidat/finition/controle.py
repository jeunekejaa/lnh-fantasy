"""Controles : mesure seule contre nos 62 stats ; hasard des essais ; gel et rebond : tireur ou gardien ; vitesse EDGE (explication seulement)."""
import sys,pathlib,json,glob; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent)); from banc import *; from banc import _col
M=pd.read_parquet(R0/'lab/revolution_v1/finition/mesures.parquet'); M=M[M.index.get_level_values(1)<=2019]; Z=pd.concat([_col(M[c]).rename(c) for c in M],axis=1); y,w,mn,_=T['finition']; ok=y.notna()&(w>mn)&(D.gp>=20); yc=y-y[ok].groupby(g).transform('mean'); base=pd.Series(np.nan,D.index)
for s in range(2016,2020):
    for d in(0,1): tr=ok&(D.season<s)&(D.isD==d); te=(D.season==s)&(D.isD==d); base[te]=mk().fit(XT[tr],yc[tr],ridgecv__sample_weight=w[tr]/w[tr].mean()).predict(XT[te])
z=ok&D.season.between(2016,2019); P={'62 stats':base,'carriere actuelle (mult)':D.mult,**{c:Z[c] for c in('carriere_h','ratage','tout_flux','role_seul','role_carriere','role_ratage')}}
zz=lambda v:(v-v[z].groupby(g).transform('mean').reindex(D.index))/v[z].groupby(g).transform('std').reindex(D.index)
P['moitie 62 + moitie role_carriere']=zz(base)+zz(Z['role_carriere']); P['moitie 62 + moitie role_ratage']=zz(base)+zz(Z['role_ratage'])
q={n:cw(v[z],y[z],w[z],D.isD[z]) for n,v in P.items()}; ids,inv=np.unique(D.pid[z],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; rng=np.random.default_rng(3); BI=[np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(300)]; isd=D.isD[z].values
for n,c in q.items(): e=[co(c,i)-co(q['62 stats'],i) for i in BI]; print(f"{n:34s} {co(c):.4f} att {co(c,isd==0):.3f} def {co(c,isd==1):.3f} | moins 62 stats {co(c)-co(q['62 stats']):+.4f} [{np.percentile(e,2.5):+.4f};{np.percentile(e,97.5):+.4f}]")
# gel / rebond : part du tireur et du gardien (ecart-type vrai par covariance entre saisons)
X=pd.read_parquet(R0/'lab/revolution_v1/finition/tirs.parquet',columns=['season','shooter','goalie','r_gel','r_rebond','r_poteau','r_cadre','but']); Y=X[X.season<=2019]
def etv(q,who,c):
    a=q.groupby([who,'season'])[c].agg(['mean','count']); a=a[a['count']>=60]; b=a.reset_index().assign(season=lambda v:v.season-1).set_index([who,'season']); m=a.join(b,rsuffix='2',how='inner'); W=np.sqrt(m['count']*m.count2); cv=(W*(m['mean']-np.average(m['mean'],weights=W))*(m.mean2-np.average(m.mean2,weights=W))).sum()/W.sum(); return 100*np.sign(cv)*np.sqrt(abs(cv))
for c in('r_gel','r_rebond','but'): print(c,'ecart-type vrai en points de % : tireur',round(etv(Y,'shooter',c),2),'gardien',round(etv(Y,'goalie',c),2))
# EDGE
F_=sorted(glob.glob(str(R0/'donnees/edge/*.json'))); j=json.loads(open(F_[len(F_)//2],encoding='utf-8').read()); print(len(F_),F_[len(F_)//2][-25:],list(j)[:20],str(j.get('topShotSpeed'))[:200])
