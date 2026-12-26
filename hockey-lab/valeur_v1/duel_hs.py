"""Duel contre la METHODE publiee de HockeyStats (reconstruite, pas leurs chiffres). duel_hs.py dev : choisit les reglages de CHAQUE camp. duel_hs.py conf : lit reglages.json, une seule lecture.
Test 1 (joueur) : buts reels 5c5 relatifs a l'equipe, saison suivante. Test 2 (equipe, leur propre test) : valeur/min de l'an 1 x minutes de l'an 2 -> diff. de buts hors filet desert de l'equipe."""
import sys,json,pathlib; MODE=sys.argv[1]; R=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'talent_v1')); import duel; from duel import *
V=R/'lab/valeur_v1'; YR=range(2016,2020) if MODE=='dev' else range(2020,2026); D=D.merge(pd.read_parquet(R/'lab/talent_v2/cibles.parquet'),on=['season','pid'],how='left'); duel.D=D
S=pd.read_parquet(V/'saisons.parquet'); S=S[S.season<=max(YR)]; PEN=.22
key=pd.MultiIndex.from_frame(D[['pid','season']])
def carte(cols,poids,den):                                                   # moyenne 3 ans ponderee par temps de glace (leurs « cartes »)
    n=pd.DataFrame(0.,index=key,columns=cols.columns); d=pd.Series(0.,index=key)
    for k in range(3): i=pd.MultiIndex.from_arrays([S.pid,S.season+k]); n+=(cols.mul(den,axis=0).set_axis(i)*poids**k).reindex(key).fillna(0); d+=(den.set_axis(i)*poids**k).reindex(key).fillna(0)
    return n.div(d.clip(lower=1),axis=0).reset_index(drop=True)
moy=lambda r,w:r-S.assign(a=r*w,w=w).groupby(['season','D'])[['a','w']].transform('sum').pipe(lambda q:q.a/q.w)
h=lambda c:S[c].clip(lower=60)/3600
def hs(le,re,lp,rp,p):
    a=carte(pd.DataFrame(dict(jeu=S[f'ev|{le}|{re}|o']-S[f'ev|{le}|{re}|d'],tir=S.gax_ev/h('ev'))),p,S.ev); b=carte(pd.DataFrame(dict(an=S[f'pp|{lp}|{rp}|o'],tan=S.gax_pp/h('pp'))),p,S.pp); c=carte(pd.DataFrame(dict(dn=-S[f'pp|{lp}|{rp}|d'])),p,S.sh); e=carte(pd.DataFrame(dict(pun=PEN*moy((S.pd-S.pc)/h('toi'),S.toi))),p,S.toi); return pd.concat([a,b,c,e],axis=1)
D['tal']=pr(NOUS,'y_iso',YR); f=D.mult-1
def nous(k): z=D.toi/3600; n=(D.pd_60-D.pc_60); n=n-n.groupby([D.season,D.isD]).transform('mean'); return pd.DataFrame(dict(jeu=D.tal,tir=f*D.xev_60,an=D.pp_o0,tan=f*D.xpp_60,dn=-D.pp_d0,pun=PEN*n*z/(z+k)))
ok=D.season.isin(YR)&D.brel.notna()&(D.n_d5>9000)
def joueur(v,m=ok): return wr(v[m].values,D.brel[m].values,D.n_d5[m].values)
J=pd.concat([pd.read_parquet(XG/f'jm_{y}.parquet',columns=['season','pid','pos','team','toi','toi_ev','toi_pp','toi_sh']) for y in range(min(YR)+1,max(YR)+2)]); J=J[J.pos!='G'].groupby(['season','team','pid'])[['toi','toi_ev','toi_pp','toi_sh']].sum().reset_index()
X=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','team','opp','goal','en']); X=X[(X.en==0)&(X.goal==1)&(X.season>min(YR))&(X.season<=max(YR)+1)]; gp=pd.concat([pd.read_parquet(MV/f'matchs_{y}.parquet',columns=['game','H','A']).assign(season=y) for y in range(min(YR)+1,max(YR)+2)]); gp=pd.concat([gp[['season','H']].set_axis(['season','team'],axis=1),gp[['season','A']].set_axis(['season','team'],axis=1)]).value_counts()
T=((X.groupby(['season','team']).size()-X.groupby(['season','opp']).size().rename_axis(['season','team']))/gp).rename('y').rename_axis(['season','team']).reset_index()
M=dict(jeu='toi_ev',tir='toi_ev',an='toi_pp',tan='toi_pp',dn='toi_sh',pun='toi')
def equipe(C,quoi=tuple(M)):
    z=C.assign(pid=D.pid.values,season=D.season.values+1); e=J.merge(z,on=['season','pid'],how='left'); v=0
    for c in quoi: q=z.groupby('season')[c].quantile(.25); v=v+e[c].fillna(e.season.map(q))*e[M[c]]/3600
    t=e.assign(v=v).groupby(['season','team']).v.sum().reset_index().merge(T,on=['season','team']); t['v']/=t.set_index(['season','team']).index.map(gp); t[['v','y']]-=t.groupby('season')[['v','y']].transform('mean'); return t
if MODE=='dev':
    res=[]
    for le in(30000,60000,120000):
        for re in('0.0','0.35','0.7'):
            for p in(.3,.5,.7,1.): C=hs(le,re,20000,'0.35',p); t=equipe(C); res.append((le,re,p,joueur(C.jeu+C.tir),joueur(C.jeu),t.v.corr(t.y)))
    r=pd.DataFrame(res,columns=['lam','memoire','poids','joueur','joueur_sans_tir','equipe']); r['moy']=(r.joueur+r.equipe)/2; print(r.sort_values('moy',ascending=False).round(4).head(8).to_string()); b=r.loc[r.moy.idxmax()]; bb=[]
    for lp in(10000,20000):
        for rp in('0.0','0.35','0.7'): t=equipe(hs(int(b.lam),b.memoire,lp,rp,b.poids)); bb.append((t.v.corr(t.y),lp,rp))
    bb=max(bb); G=dict(hs=[int(b.lam),b.memoire,bb[1],bb[2],float(b.poids)],k=20)
else: G=json.loads((R/'valeur_v1/reglages.json').read_text())
H=hs(*G['hs']); N=nous(G['k'])
for c in H: D['h_'+c]=H[c]
HF=['h_'+c for c in H]
# valeur globale : on PREVOIT la valeur (jeu isole + tir) de la saison suivante, puis on additionne les situations
nx=S.assign(season=S.season-1); nx=pd.DataFrame(dict(pid=nx.pid,season=nx.season,v_jeu=nx['ev|60000|0.0|o']-nx['ev|60000|0.0|d'],v_tir=nx.gax_ev/h('ev'),v_an=nx['pp|20000|0.0|o']+nx.gax_pp/h('pp'),w_ev=nx.ev,w_pp=nx.pp)); nx['v_ev']=nx.v_jeu+nx.v_tir; D=D.merge(nx,on=['pid','season'],how='left'); duel.D=D
def glob(F):
    a=pr(F,'v_ev',YR,'w_ev',9000); b=pr(F,'v_an',YR,'w_pp',3600); return N.assign(jeu=a,tir=0.,an=b,tan=0.)
VG={'GLOBALE nous':glob(NOUS),'GLOBALE nous+recette HS':glob(NOUS+HF)}
VG['GLOBALE moitie-moitie']=(VG['GLOBALE nous+recette HS']+H.assign(jeu=H.jeu+H.tir,tir=0.,an=H.an+H.tan,tan=0.)*.5)
P={'points/60 (repere)':D.G_60+D.A1_60+D.A2_60,'HS : jeu + tir (leur recette)':H.jeu+H.tir,'HS sans le tir':H.jeu,'HS + apprentissage':pr(HF,'brel',YR),'HS + stats visibles + apprentissage':pr(HF+BOX,'brel',YR),'NOUS addition (talent + finition)':N.jeu+N.tir,'NOUS appris':pr(NOUS,'brel',YR),'NOUS appris + HS':pr(NOUS+HF,'brel',YR)}
P.update({k:v.jeu+v.tir for k,v in VG.items()})
rng=np.random.default_rng(4); z=D[ok]; ids,inv=np.unique(z.pid,return_inverse=True); g=[np.flatnonzero(inv==i) for i in range(len(ids))]; B=[np.concatenate([g[k] for k in rng.integers(0,len(ids),len(ids))]) for _ in range(300)]; ref='HS : jeu + tir (leur recette)'; y,w=z.brel.values,z.n_d5.values; q0=P[ref][ok].values; b0=[wr(q0[i],y[i],w[i]) for i in B]; mv=ok&(D.n_team!=D.team)
print('\nreglages',G,'\nTEST 1 joueur n=',len(z),'(changent d equipe',int(mv.sum()),')')
for k,v in P.items():
    a=v[ok].values; d=[wr(a[i],y[i],w[i])-c for i,c in zip(B,b0)]; s=sum(joueur(v,ok&(D.season==t))>joueur(P[ref],ok&(D.season==t)) for t in YR); print(f'{k:38s} {joueur(v):.4f} ecart {joueur(v)-joueur(P[ref]):+.4f} [{np.percentile(d,2.5):+.4f};{np.percentile(d,97.5):+.4f}] {s}/{len(YR)} | changent {joueur(v,mv):.4f}')
E={'HS leur recette':equipe(H),'HS sans tir':equipe(H,('jeu','an','dn','pun')),'NOUS addition':equipe(N),'NOUS sans tir':equipe(N,('jeu','an','dn','pun')),'NOUS jeu seul':equipe(N,('jeu',))}; E.update({k:equipe(v) for k,v in VG.items()}); t0=E['HS leur recette']; n=len(t0); B=[rng.integers(0,n,n) for _ in range(2000)]; co=lambda a,b:np.corrcoef(a,b)[0,1]; print('\nTEST 2 equipes n=',n)
for k,t in E.items(): d=[co(t.v.values[i],t.y.values[i])-co(t0.v.values[i],t0.y.values[i]) for i in B]; print(f'{k:20s} r={t.v.corr(t.y):.4f} ecart {t.v.corr(t.y)-t0.v.corr(t0.y):+.4f} [{np.percentile(d,2.5):+.4f};{np.percentile(d,97.5):+.4f}] pente {np.polyfit(t.v,t.y,1)[0]:.2f}')
if MODE=='dev': (R/'valeur_v1/reglages_dev.json').write_text(json.dumps(G))