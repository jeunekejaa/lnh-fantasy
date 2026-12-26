"""Chaque case = plusieurs mesures, poids appris sur les saisons passees pour prevoir la MEME habilete la saison suivante. Contre la case actuelle (une seule stat).
cases.py dev (2015-2019) | conf (2020-2025, une lecture). Attaquants et defenseurs separes. Pas d'age ni de temps de glace : une case decrit une habilete."""
import sys,pathlib,warnings; warnings.filterwarnings('ignore'); R=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'talent_v1')); import duel; from duel import *
MO=pd.read_parquet(R/'lab/cases_v1/mesures.parquet'); N=[c for c in MO if c not in('pid','season')]; key=pd.MultiIndex.from_frame(D[['pid','season']])
A=sum((MO.assign(season=MO.season+k).set_index(['pid','season'])[N]*.5**k).reindex(key).fillna(0) for k in(0,1,2)); A.index=D.index; g=[D.season,D.isD]
def tx(n,d,k):                                                                # taux ramene vers la moyenne de la position (k = unites de prudence)
    n,d=A[n] if isinstance(n,str) else n,A[d] if isinstance(d,str) else d; m=n.groupby(g).transform('sum')/d.groupby(g).transform('sum').clip(lower=1e-9); return (n+k*m)/(d+k)
H=3600.; ev=A.ev/H; pp=A['pp']/H; to=A.toi/H
F=dict(
 volume=tx('tir',ev,3),qualite=tx('xg','tir',40),dangereux=tx('gros',ev,3),enclave=tx('slot',ev,3),rebonds=tx('reb',ev,5),rapides=tx('vite',ev,5),devies=tx('dev',ev,5),reb_crees=tx('rcree',ev,5),part=tx('xg',A.xg+A.c_xg,8),xg60=D.xev_60,
 carriere=D.mult,fin_loin=tx(A.l_but,A.l_xg,8),fin_pres=tx(A.p_but,A.p_xg,12),cadre=tx('a_net','a_tir',80),fin_an=tx('an_but','an_xg',6),fin_rec=tx('a_but','a_xg',15),
 passe1=tx('A1',to,8),passe2=tx('A2',to,8),coeq_xg=tx('c_xg',ev,4),coeq_gros=tx('c_gros',ev,4),coeq_buts=tx('c_but',ev,8),coeq_qual=tx('c_xg','c_tir',150),
 an_xg=tx('an_xg',pp,1),an_tir=tx('an_tir',pp,1),an_gros=tx('an_gros',pp,1),an_buts=tx('an_but',pp,3),an_part=tx('pp','an_eq',.5*H),an_effet=D.pp_o0,an_effet_b=D.pp_og,
 iso_o=D.ev_o0,iso_ob=D.ev_og,rel_o=D.rf,brut_o=D.of,but_o=D.obf,iso_d=D.ev_d0,iso_db=D.ev_dg,rel_d=D.ra,brut_d=D.oa,but_d=D.oba,provoque=D.pd_60,prise=D.pc_60)
F.update(tentes=tx(A.tir+A.tb_ev,ev,3),passe_ev=tx('p1_ev',ev,8),passe2_ev=tx('p2_ev',ev,8),recup_O=tx('vol_O',to,8),perte_O=tx('perte_O',to,8),
 passe_an=tx('p1_an',pp,3),passe2_an=tx('p2_an',pp,3),coeq_tir=tx('c_tir',ev,4),
 contre_tir=tx('d_tir',ev,4),contre_gros=tx('d_gros',ev,4),contre_qual=tx('d_xg','d_tir',150),bloque=tx('bloque',ev,3),recup_D=tx('vol_D',to,8),perte_D=tx('perte_D',to,8),adv=D.pp_d0,
 min_prov=tx('min_prov',to,8),min_prise=tx('min_prise',to,8),min_prise_O=tx('min_prise_O',to,8),dist=-tx('l_tir','a_tir',40),moy_xg=tx('a_xg','a_tir',40),buts60=tx('a_but',to,8))
F=pd.DataFrame(F); 
F0=F.copy()
for c in F: q=F[c].groupby(g); F[c]=((F[c]-q.transform('mean'))/q.transform('std')).fillna(0)
n=MO.assign(season=MO.season-1).set_index(['pid','season'])[N].reindex(key); n.index=D.index
T=dict(chances=((n.xg+n.p1_ev)*H/n.ev,n.ev,9000,1),finition=(100*(n.a_but-n.a_xg)/n.a_tir,n.a_tir,60,1),passes=(n.A1*H/n.toi,n.toi,12000,1),avantage=((n.an_but+n.p1_an)*H/n.pp,n['pp'],3600,1),attaque=(D.n_so,D.n_d5,9000,1),defense=(D.n_sd,D.n_d5,9000,-1),discipline=((D.n_pd-D.n_pc)*H/D.n_toi if 'n_pd' in D else None,n.toi,12000,1))
pen=pd.concat([pd.read_parquet(MV/f'pen_{y}.parquet').assign(season=y-1) for y in range(2015,2027)]); a=pen.groupby(['drw','season']).size().reindex(key).fillna(0).values-pen.groupby(['com','season']).size().reindex(key).fillna(0).values; T['discipline']=(pd.Series(a,D.index)*H/n.toi,n.toi,12000,1)
CASES=dict(chances=['xg60','tentes','volume','qualite','dangereux','enclave','rebonds','rapides','devies','reb_crees','passe_ev','passe2_ev','coeq_xg','recup_O','perte_O'],finition=['carriere','fin_rec','fin_pres','fin_loin','fin_an','cadre','buts60','an_part'],passes=['passe_ev','passe2_ev','passe_an','passe2_an','passe1','passe2','coeq_xg','coeq_gros','coeq_qual','an_part'],avantage=['an_xg','an_tir','an_gros','an_buts','passe_an','passe2_an','an_part','an_effet','an_effet_b'],attaque=['iso_o','iso_ob','rel_o','brut_o','but_o','coeq_tir','coeq_gros','xg60','passe_ev','recup_O'],defense=['iso_d','iso_db','rel_d','brut_d','but_d','contre_tir','contre_gros','contre_qual','bloque','recup_D','perte_D','adv'],discipline=['provoque','prise','min_prov','min_prise','min_prise_O'])
SEULE=dict(chances=D.xev_60,finition=D.mult,passes=D.A1_60,avantage=D.xpp_60,attaque=D.ev_o0,defense=D.ev_d0,discipline=D.pd_60-D.pc_60)
def appris(k,yrs,coef=False):
    y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&(D.gp>=20); out=pd.Series(np.nan,D.index); K={}
    for d in(0,1):
        for s in yrs:
            a=ok&(D.season<s)&(D.isD==d); te=(D.season==s)&(D.isD==d); yc=y-y[ok].groupby(g).transform('mean'); m=mk().fit(F.loc[a,CASES[k]],yc[a],ridgecv__sample_weight=w[a]/w[a].mean()*1.); out[te]=m.predict(F.loc[te,CASES[k]])
            if coef and s==max(yrs): K[d]=dict(zip(CASES[k],m[-1].coef_/m[0].scale_))
    return (out,K) if coef else out
def cw(p,y,w,d): f=pd.DataFrame(dict(p=p,y=y,w=w,s=D.season[p.index],d=d)); h=[f.s,f.d]; [f.__setitem__(c,f[c]-(f[c]*f.w).groupby(h).transform('sum')/f.w.groupby(h).transform('sum')) for c in('p','y')]; f['p']=f.p/f.groupby(['s','d']).p.transform('std'); f['y']=f.y/f.groupby(['s','d']).y.transform('std'); return f
if __name__=='__main__':
    MODE=sys.argv[1]; YR=range(2016,2020) if MODE=='dev' else range(2020,2026); rng=np.random.default_rng(6); print(f'{MODE} : correlation avec la meme habilete la saison suivante (dans la meme position et saison)')
    for k in CASES:
        y,w,mn,sg=T[k]; ok=y.notna()&(w>mn)&D.season.isin(YR)&(D.gp>=20); P={'seule':SEULE[k],'mesures':appris(k,YR)}; SI=dict(chances=D.xev_60+F0.passe_ev,avantage=D.xpp_60+F0.passe_an).get(k); P|={'somme':SI} if SI is not None else {}; q={a:cw(v[ok].astype(float),y[ok],w[ok],D.isD[ok]) for a,v in P.items()}
        co=lambda z,i=slice(None):(lambda p,t,w:(w*p*t).sum()/np.sqrt((w*p*p).sum()*(w*t*t).sum()))(z.p.values[i],z.y.values[i],z.w.values[i]); r={a:co(z) for a,z in q.items()}; ids,inv=np.unique(D.pid[ok],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; B=[np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(200)]; d=[co(q['mesures'],i)-co(q['seule'],i) for i in B]; st=sum(co(q['mesures'],(q['seule'].s==s).values)>co(q['seule'],(q['seule'].s==s).values) for s in YR)
        print(f'{k:11s} n={int(ok.sum())} seule {r["seule"]:.3f} mesures {r["mesures"]:.3f} ecart {r["mesures"]-r["seule"]:+.3f} [{np.percentile(d,2.5):+.3f};{np.percentile(d,97.5):+.3f}] {st}/{len(YR)}'+(f' | somme simple a 2 termes {r["somme"]:.3f}' if 'somme' in r else ''),flush=True)