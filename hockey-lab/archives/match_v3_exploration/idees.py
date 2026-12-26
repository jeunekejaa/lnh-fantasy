"""EXPLORATION (2016-2019) : nouvelles idees ajoutees une a une a V3. Aucune cote lue pour choisir."""
from dev import *; import json,bisect; from collections import defaultdict; from paths import ROOT
S2=SETS['tout']; Y=range(2012,2027); cat=lambda n:pd.concat([pd.read_parquet(OUT/f'{n}_{y}.parquet') for y in Y],ignore_index=True)
G=cat('matchs').sort_values(['date','start','game']); H=cat('hab'); H=H[H.pos!='G']; hb=H.groupby(['game','team']).pid.apply(set).to_dict(); d0=pd.to_datetime(G.date).min(); G['j']=(pd.to_datetime(G.date)-d0).dt.days
F0=pd.read_parquet(OUT/'traits.parquet').set_index('game'); I=pd.read_parquet(OUT/'impact_ev.parquet').fillna(0); IM={b:dict(zip(z.pid,z.o0-z.d0)) for b,z in I.groupby('bloc')}; bs=sorted(IM)
born={}
for q in (ROOT/'donnees/bios3').glob('*.json'): 
    b=json.loads(q.read_text()).get('b'); 
    if b: born[int(q.stem)]=pd.Timestamp(b)
xf=cat('seq'); xf=xf[(xf.gh==1)&(xf.ga==1)].groupby('game')[['xh','xa']].sum()
el=defaultdict(float); eg=defaultdict(float); hist=defaultdict(list); seas={}; duo=defaultdict(float); rows=[]
for r in G.itertuples(index=False):
    s=r.game//1000000; rec={'game':r.game}
    for t in(r.H,r.A):
        if seas.get(t)!=s: el[t]*=.6; eg[t]*=.6; hist[t]=[]; seas[t]=s
    v=IM.get(bs[max(bisect.bisect_right(bs,r.j//10)-1,0)],{}); D_=pd.Timestamp(r.date); o={}
    for t in(r.H,r.A):
        ids=hb.get((r.game,t),set()); h=hist[t]; cnt=defaultdict(int)
        for q in h[-20:]:
            for i in q: cnt[i]+=1
        reg={i for i,c in cnt.items() if c>=min(12,.6*len(h[-20:]))} if len(h)>=5 else set(); mi=reg-ids; ag=[(D_-born[i]).days/365.25 for i in ids if i in born]; vv=sorted((v.get(i,0) for i in ids),reverse=True)
        o[t]=dict(elo=el[t],elog=eg[t],abs_n=len(mi),abs_v=sum(v.get(i,0) for i in mi),age=np.mean(ag) if ag else 27,jeune=np.mean([a<23.5 for a in ag]) if ag else 0,vieux=np.mean([a>32 for a in ag]) if ag else 0,top3=sum(vv[:3]),bas6=sum(vv[-6:]),stab=np.mean([len(ids&q)/max(len(ids),1) for q in h[-10:]]) if h else .8)
    for k in o[r.H]: rec[k]=o[r.H][k]-o[r.A][k]
    rows.append(rec)
    for t in(r.H,r.A): hist[t].append(hb.get((r.game,t),set()))
    if r.game in xf.index:
        m=xf.xh[r.game]-xf.xa[r.game]; e=m-(el[r.H]-el[r.A]+.15); el[r.H]+=.035*e; el[r.A]-=.035*e
    m=np.clip((r.hs or 0)-(r.as_ or 0),-3,3); e=m-(eg[r.H]-eg[r.A]+.25); eg[r.H]+=.03*e; eg[r.A]-=.03*e
D=D.merge(pd.DataFrame(rows),on='game'); f=F0.loc[D.game]; k=np.minimum((f.h_n+f.v_n).values/80,1)
for c in('r_eo','r_ed','lx','lt'): D[c+'_n']=D[c]*k
hn=f.h_r_po.values*0; D['pp_x']=(f.h_r_po+f.v_r_pd).values*(f.v_r_pc+f.h_r_pdr).values-(f.v_r_po+f.h_r_pd).values*(f.h_r_pc+f.v_r_pdr).values
D['rythme']=(f.h_r_ix+f.v_r_ix).values*D.r_ix; D['mois']=pd.to_datetime(D.date).dt.month.isin([10,11])*1.; D['tot_c']=D.r_a1*D.mois
IDE={'force ajustee a l adversaire (xG)':['elo'],'force ajustee (buts)':['elog'],'les deux':['elo','elog'],'reguliers absents':['abs_n','abs_v'],'age':['age','jeune','vieux'],'vedettes / profondeur':['top3','bas6'],'chimie (stabilite)':['stab'],'poids selon avancement saison':['r_eo_n','r_ed_n','lx_n','lt_n'],'duel AN x penalites':['pp_x'],'rythme de jeu':['rythme']}
T=[2016,2017,2018,2019]; te=D[D.season.isin(T)].sort_values('season',kind='stable'); y=te.win.values
run=lambda c:np.concatenate([fp(D[D.season<s],D[D.season==s],c,'log',.003) for s in T]); b=br(run(S2),y); u,i=np.unique(te.date.values,return_inverse=True); N=np.bincount(i); rng=np.random.default_rng(0); B=[rng.integers(0,len(N),len(N)) for _ in range(1000)]; print('V3',round(b.mean(),5))
def show(n,c): d=br(run(c),y)-b; s=np.bincount(i,d); l,h=np.percentile([s[q].sum()/N[q].sum() for q in B],[2.5,97.5]); print(f'{n:34s} {d.mean():+.5f} [{l:+.5f};{h:+.5f}] saisons {sum(d[te.season==q].mean()<0 for q in T)}/4')
for n,c in IDE.items(): show(n,S2+c)
show('TOUTES ensemble',list(dict.fromkeys(S2+sum(IDE.values(),[]))))
print('\nretraits : a quoi tient V3 ?')
for n,c in {'sans impact isole':[c for c in S2 if not c.startswith(('r_eo','r_ed','r_ego','r_egd','r_po','r_pd'))or c=='r_pdr'],'sans gardien':[c for c in S2 if c not in('gk','gkc','gb2b')],'sans calendrier':[c for c in S2 if c not in CAL],'sans production (ix,passes)':[c for c in S2 if c not in('r_ix','r_a1','r_a2','r_fin')],'sans penalites':[c for c in S2 if c not in('r_pc','r_pdr','lpt')]}.items(): show(n,c)
x=pd.read_parquet(OUT/'pred_marche.parquet'); x=x[x.season>=2021]; d=br(x['mkt+soir'],x.win)-br(x['mkt recal'],x.win); print('\nEcart-type par match du gain (melange - marche)',round(d.std(),5)); 
for g in(.0004,.0008,.0012,.002): print(f'gain vrai {g}: matchs requis pour 80 % de chances de le prouver ~{int((2.49*d.std()/g)**2)} (saison = 1344)')
print('correlation V3 / marche',np.corrcoef(x.lm,x.ls)[0,1].round(3),'| desaccord moyen',(x.mkt-x.soir).abs().mean().round(3)); q=(x.mkt-x.soir).abs()>.07; z=x[q]; print('gros desaccords (>7 pts):',len(z),'V3',br(z.soir,z.win).mean().round(4),'marche',br(z.mkt,z.win).mean().round(4),'melange',br(z['mkt+soir'],z.win).mean().round(4))
