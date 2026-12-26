# Simulateur du classement et des series LNH, historiquement honnete (forces figees a la date de depart)
import pandas as pd, numpy as np, json, sys
from sklearn.linear_model import LogisticRegression
L='/home/claude/lab/'
NS=int(sys.argv[1]) if len(sys.argv)>1 else 10000
SEAS=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else [2016,2017,2018,2021,2022,2023,2024,2025]
SIG=float(sys.argv[3]) if len(sys.argv)>3 else 0.0
TAG=sys.argv[4] if len(sys.argv)>4 else str(NS)
MONTHS=[(0,11),(0,12),(1,1),(1,2),(1,3),(1,4)]
d=pd.read_pickle(L+'gm_pred.pkl'); f=pd.read_pickle(L+'lu_feat.pkl'); cand=pd.read_pickle(L+'gk11_cands.pkl'); sc=pd.read_pickle(L+'scores.pkl')
tg=pd.read_pickle(L+'tg.pkl'); tg=tg[tg.gameId.astype(str).str[4:6]=='02'].copy(); tg['gameId']=tg.gameId.astype(int); tg['dt']=pd.to_datetime(tg.date)
off=json.load(open(L+'sim/official.json'))
V2=['d_xg','d_g','d_gsax','b2b_h','b2b_a','rest_d','ed_cre','ed_dfa','ed_xgd']
fh=f.add_prefix('h_').rename(columns={'h_gameId':'gameId','h_team':'home'}); fa=f.add_prefix('v_').rename(columns={'v_gameId':'gameId','v_team':'away'})
D=d.merge(fh,on=['gameId','home']).merge(fa,on=['gameId','away'])
for k in ['xgd','cre','dfa']: D['ed_'+k]=D['h_e_'+k]-D['v_e_'+k]
D['dt']=pd.to_datetime(D.date)
# etat pre-match par equipe-match
no1=cand.sort_values('share').groupby(['gameId','team']).tail(1).set_index(['gameId','team']).gs
S=pd.concat([
  pd.DataFrame({'gameId':D.gameId,'team':D.home,'dt':D.dt,'season':D.season,'x':D.hx,'xa':D.hxa,'g':D.hg,'ga':D.hga,'cre':D.h_e_cre,'dfa':D.h_e_dfa,'xgd':D.h_e_xgd}),
  pd.DataFrame({'gameId':D.gameId,'team':D.away,'dt':D.dt,'season':D.season,'x':D.ax,'xa':D.axa,'g':D.ag,'ga':D.aga,'cre':D.v_e_cre,'dfa':D.v_e_dfa,'xgd':D.v_e_xgd})])
S['gs']=[no1.get((a,b),0.0) for a,b in zip(S.gameId,S.team)]
S=S.sort_values('dt')
# P(egalite) selon la structure de D (ajuste sur DEV) et victoire reg. deduite de V2.1
TA,TB=0.2403,-0.4355
def series_matrix(Pg):
    n=len(Pg); SP=np.zeros((n,n)); pat=[0,0,1,1,0,1,0]
    for i in range(n):
        for j in range(n):
            if i==j: continue
            st={(0,0):1.0}
            for gnum in range(7):
                p=Pg[i,j] if pat[gnum]==0 else 1-Pg[j,i]; ns={}
                for (a,b),pr in st.items():
                    if a==4 or b==4: ns[(a,b)]=ns.get((a,b),0)+pr; continue
                    ns[(a+1,b)]=ns.get((a+1,b),0)+pr*p; ns[(a,b+1)]=ns.get((a,b+1),0)+pr*(1-p)
                st=ns
            SP[i,j]=sum(pr for (a,b),pr in st.items() if a==4)
    return SP
def series_prob(ph,pa):
    pat=[1,1,0,0,1,0,1]; st={(0,0):np.ones_like(ph)}
    for g in pat:
        p=ph if g else pa; ns={}
        for (a,b),pr in st.items():
            if a==4 or b==4: ns[(a,b)]=ns.get((a,b),0)+pr; continue
            ns[(a+1,b)]=ns.get((a+1,b),0)+pr*p; ns[(a,b+1)]=ns.get((a,b+1),0)+pr*(1-p)
        st=ns
    return sum(pr for (a,b),pr in st.items() if a==4)
rows=[]
for s in SEAS:
    tr=D[(D.season<s)&(D.season>=2015)]; mdl=LogisticRegression(C=10,max_iter=1000).fit(tr[V2],tr.win); w=mdl.coef_[0]; b0=mdl.intercept_[0]
    trs=sc.loc[sc.index.isin(tr.gameId)]; po=float(trs[trs.fin!='REG'].w.mean())
    st_=pd.DataFrame(off[str(s)]['standings']); teams=sorted(st_.teamAbbrev); ix={t:i for i,t in enumerate(teams)}; T=len(teams)
    div=st_.set_index('teamAbbrev').divisionName.reindex(teams).values; conf=st_.set_index('teamAbbrev').conferenceName.reindex(teams).values
    actpts=st_.set_index('teamAbbrev').points.reindex(teams).values
    br=off[str(s)]['bracket']['series']; idab={}
    for x in br:
        for k in ('topSeedTeam','bottomSeedTeam'):
            if x.get(k): idab[x[k]['id']]=x[k]['abbrev']
    reach={r:set() for r in range(1,6)}
    for x in br:
        r=x['playoffRound']
        if r==1:
            for k in ('topSeedTeam','bottomSeedTeam'): reach[1].add(x[k]['abbrev'])
        if x.get('winningTeamId'): reach[r+1].add(idab[x['winningTeamId']])
    sg=tg[tg.season==s]; home=sg[sg.home==1].merge(sg[sg.home==0][['gameId','team','b2b','rest']].rename(columns={'team':'away','b2b':'b2b_a','rest':'rest_a'}),on='gameId')
    home=home.merge(sc[['fin']],left_on='gameId',right_index=True)
    for (yo,mo) in MONTHS:
        Tdt=pd.Timestamp(s+yo,mo,1); rng=np.random.default_rng(s*100+mo)
        done=home[home.dt<Tdt]; rem=home[home.dt>=Tdt]
        if len(rem)==0: continue
        # etat fige : premier match de chaque equipe a partir de T
        stt=S[(S.season==s)&(S.dt>=Tdt)].groupby('team').first().reindex(teams)
        V=stt[['x','xa','g','ga','gs','cre','dfa','xgd']].values
        # points acquis
        pts=np.zeros(T); RW=np.zeros(T); ROW=np.zeros(T); W=np.zeros(T)
        for r in done.itertuples():
            h,a=ix[r.team],ix[r.away]; hw=r.wins==1; win_,los=(h,a) if hw else (a,h)
            pts[win_]+=2; W[win_]+=1
            if r.fin=='REG': RW[win_]+=1
            else: pts[los]+=1
            if r.fin!='SO': ROW[win_]+=1
        def feat(hi,ai,bh,ba,rd):
            vh,va=V[hi],V[ai]
            return np.c_[(vh[:,0]-vh[:,1])-(va[:,0]-va[:,1]),(vh[:,2]-vh[:,3])-(va[:,2]-va[:,3]),vh[:,4]-va[:,4],bh,ba,rd,vh[:,5]-va[:,5],vh[:,6]-va[:,6],vh[:,7]-va[:,7]]
        hi=rem.team.map(ix).values; ai=rem.away.map(ix).values
        rd=np.where(rem.rest.notna()&rem.rest_a.notna(),np.clip(rem.rest.fillna(3),1,4)-np.clip(rem.rest_a.fillna(3),1,4),0)
        Z=feat(hi,ai,rem.b2b.values,rem.b2b_a.values,rd)@w+b0
        EPS=rng.normal(0,SIG,(NS,T)) if SIG>0 else np.zeros((NS,T))
        Pts=np.tile(pts,(NS,1)); Rw=np.tile(RW,(NS,1)); Row=np.tile(ROW,(NS,1)); Ww=np.tile(W,(NS,1))
        U=rng.random((NS,len(rem))); U2=rng.random((NS,len(rem)))
        for k in range(len(rem)):
            h,a=hi[k],ai[k]; u=U[:,k]
            Pk=1/(1+np.exp(-(Z[k]+EPS[:,h]-EPS[:,a]))); tk=TA+TB*(Pk-0.5)**2; pk=Pk-tk*po
            regh=u<pk; isT=(u>=pk)&(u<pk+tk); otH=isT&(U2[:,k]<po)
            hw=regh|otH; aw=~hw
            Pts[:,h]+=2*hw+(isT&aw); Pts[:,a]+=2*aw+(isT&hw)
            Ww[:,h]+=hw; Ww[:,a]+=aw; Rw[:,h]+=regh; Rw[:,a]+=aw&~isT; Row[:,h]+=hw; Row[:,a]+=aw  # ROW : fusillade non distinguee (approximation)
        tb1=Rw if s>=2019 else Row
        key=Pts*1e8+tb1*1e5+Row*1e2+Ww+rng.random((NS,T))*0.9
        # matrice de match de series (forces figees, sans b2b)
        I,J=np.meshgrid(np.arange(T),np.arange(T),indexing='ij')
        LG=(feat(I.ravel(),J.ravel(),np.zeros(T*T),np.zeros(T*T),np.zeros(T*T))@w+b0).reshape(T,T)
        q=np.zeros((NS,T)); r2=np.zeros((NS,T)); r3=np.zeros((NS,T)); r4=np.zeros((NS,T)); cup=np.zeros((NS,T))
        ar=np.arange(NS)
        def play(A,B):
            ka=key[ar,A]; kb=key[ar,B]; hiS=np.where(ka>=kb,A,B); loS=np.where(ka>=kb,B,A)
            dl=EPS[ar,hiS]-EPS[ar,loS]
            ph=1/(1+np.exp(-(LG[hiS,loS]+dl))); pa=1-1/(1+np.exp(-(LG[loS,hiS]-dl)))
            pw=series_prob(ph,pa)
            return np.where(rng.random(NS)<pw,hiS,loS)
        champs=[]
        for c in sorted(set(conf)):
            dv=sorted(set(div[conf==c])); seeds={}
            inq=np.zeros((NS,T),bool)
            for dd in dv:
                m=np.where(div==dd)[0]; o=m[np.argsort(-key[:,m],axis=1)]
                seeds[dd]=o[:,:3]; inq[ar[:,None],o[:,:3]]=True
            cm=np.where(conf==c)[0]; kk=np.where(inq[:,cm],-1e18,key[:,cm]); o=cm[np.argsort(-kk,axis=1)]; wc1,wc2=o[:,0],o[:,1]
            inq[ar,wc1]=True; inq[ar,wc2]=True; q+=inq
            d1,d2=dv; a1,b1=seeds[d1][:,0],seeds[d2][:,0]; a1best=key[ar,a1]>=key[ar,b1]
            oppA=np.where(a1best,wc2,wc1); oppB=np.where(a1best,wc1,wc2)
            wA1=play(a1,oppA); wA2=play(seeds[d1][:,1],seeds[d1][:,2]); wB1=play(b1,oppB); wB2=play(seeds[d2][:,1],seeds[d2][:,2])
            for x_ in (wA1,wA2,wB1,wB2): r2[ar,x_]+=1
            wa=play(wA1,wA2); wb=play(wB1,wB2); r3[ar,wa]+=1; r3[ar,wb]+=1
            cw=play(wa,wb); r4[ar,cw]+=1; champs.append(cw)
        cup[ar,play(champs[0],champs[1])]+=1
        for t_ in teams:
            i=ix[t_]
            rows.append(dict(season=s,start=Tdt.date(),team=t_,rem=len(rem),pts_pred=Pts[:,i].mean(),pts_sd=Pts[:,i].std(),pts_act=actpts[i],
                pq=q[:,i].mean(),pr2=r2[:,i].mean(),pr3=r3[:,i].mean(),pr4=r4[:,i].mean(),pcup=cup[:,i].mean(),
                aq=int(t_ in reach[1]),ar2=int(t_ in reach[2]),ar3=int(t_ in reach[3]),ar4=int(t_ in reach[4]),acup=int(t_ in reach[5])))
        print(s,Tdt.date(),'matchs restants',len(rem),'| OT dom',round(po,3),flush=True)
pd.DataFrame(rows).to_pickle(L+f'sim/sim_{TAG}.pkl')
