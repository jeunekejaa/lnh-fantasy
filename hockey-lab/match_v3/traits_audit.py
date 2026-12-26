"""Une ligne par match : tout ce qui est connu AVANT la mise au jeu. Prefixes : e_ = alignement du dernier match (matin), r_ = joueurs habilles ce soir (connu a l'echauffement, comme la cote de fermeture)."""
import time,numpy as np,pandas as pd; from collections import defaultdict
from paths import OUT,XG
import sys; FIN=int(sys.argv[1]) if len(sys.argv)>1 else 9999999999; NOM=sys.argv[2] if len(sys.argv)>2 else 'traits'; Y=range(2012,2027); cat=lambda n:pd.concat([pd.read_parquet(OUT/f'{n}_{y}.parquet') for y in Y],ignore_index=True)
G=cat('matchs'); G['season']=G.game//1000000; LIM=G[G.game<=FIN].date.max(); GARDE=set(G[G.date<=LIM].game); G=G[G.game.isin(GARDE)].reset_index(drop=True); G=G.sort_values(['date','start','game']).reset_index(drop=True); d0=pd.to_datetime(G.date).min(); G['jour']=(pd.to_datetime(G.date)-d0).dt.days
S=cat('seq'); S=S[S.game.isin(GARDE)]; X=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','t','team','opp','home','shooter','goalie','goal','en','own_en','sk_for','sk_ag','xg_cal','mult','diff']); X=X[X.game.isin(GARDE)]
# equipe-match : 5c5 ajuste au pointage, AN
full=(S.gh==1)&(S.ga==1); ev=S[full&(S.nh==5)&(S.na==5)].copy(); ev['dc']=ev.dif.clip(-3,3)
q=ev[ev.game<2016000000].groupby('dc')[['xh','xa','dur']].sum(); adjh=(q.xh.sum()/q.dur.sum())/(q.xh/q.dur); adja=(q.xa.sum()/q.dur.sum())/(q.xa/q.dur)   # effet du pointage : constante de la ligue
ev['xh']*=ev.dc.map(adjh); ev['xa']*=ev.dc.map(adja); E=ev.groupby('game')[['xh','xa','bh','ba','dur']].sum()
p1=S[full&(S.nh>S.na)].groupby('game')[['xh','dur']].sum(); p2=S[full&(S.nh<S.na)].groupby('game')[['xa','dur']].sum()
T=G[['game']].merge(E,left_on='game',right_index=True,how='left').merge(p1.rename(columns={'xh':'pph','dur':'tph'}),left_on='game',right_index=True,how='left').merge(p2.rename(columns={'xa':'ppa','dur':'tpa'}),left_on='game',right_index=True,how='left').fillna(0).set_index('game').to_dict('index')
tot=X[X.en==0].groupby(['game','team'])[['xg_cal','goal']].sum().to_dict('index')
# gardiens : partant = premier a recevoir un tir ; GSAx par match
g=X[(X.en==0)&(X.goalie>0)].sort_values(['game','t']); start=g.groupby(['game','opp']).goalie.first().to_dict(); gs=g.assign(v=g.xg_cal-g.goal).groupby(['game','goalie']).agg(v=('v','sum'),n=('xg_cal','sum')).to_dict('index')
# joueurs
J=pd.concat([pd.read_parquet(XG/f'jm_{y}.parquet') for y in Y],ignore_index=True); n=X[X.en==0].groupby(['game','shooter']).agg(ix=('xg_cal','sum'),mult=('mult','first')); J=J.merge(n,left_on=['game','pid'],right_index=True,how='left').fillna({'ix':0})
pen=cat('pen'); c=pen.groupby(['game','com']).size().rename('pc'); w=pen.groupby(['game','drw']).size().rename('pd'); J=J.merge(c,left_on=['game','pid'],right_index=True,how='left').merge(w,left_on=['game','pid'],right_index=True,how='left').fillna({'pc':0,'pd':0})
J=J[J.game.isin(GARDE)]; JM={k:list(z.itertuples(index=False)) for k,z in J[['game','team','pid','toi_ev','toi_pp','toi_sh','toi','ix','mult','G','A1','A2','pc','pd','pos']].groupby(['game','team'])}
H=cat('hab'); H=H[(H.pos!='G')&H.game.isin(GARDE)]; HB=H.groupby(['game','team']).pid.apply(list).to_dict()
imp={}
for m in('ev','pp'):
    for b,z in pd.read_parquet(OUT/f'impact_{m}.parquet').fillna(0).groupby('bloc'): imp[(m,b)]={r[0]:r[1:] for r in z[['pid','o0','d0','o1','d1','og','dg']].itertuples(index=False,name=None)}
bl={m:sorted(b for k,b in imp if k==m) for m in('ev','pp')}
import bisect
def R(m,j): b=bl[m]; i=bisect.bisect_right(b,j)-1; return imp[(m,b[i])] if i>=0 else {}
Z=(0.,)*6; P={}; TM={}; GK={}; last={}; hist=defaultdict(list); rows=[]; LAST={}
def pl(i,s):
    p=P.get(i)
    if p is None: return None
    if p['s']!=s:
        for k in p['a']: p['a'][k]*=(1 if k=='mu' else .6)
        p['s']=s
    return p
def line(ids,s,j):
    e,q=R('ev',j),R('pp',j); L=[]
    for i in ids:
        p=pl(i,s); L.append((i,p['a'] if p else None))
    if len(L)<12: return None
    tev=np.array([a['te']/a['n'] if a else 600. for _,a in L]); tpp=np.array([(a['tp'])/(a['n']) if a else 5. for _,a in L]); tsh=np.array([a['ts']/a['n'] if a else 20. for _,a in L]); ta=np.array([a['t']/a['n'] if a else 660. for _,a in L])
    I=np.array([e.get(i,Z) for i,_ in L]); Q=np.array([q.get(i,Z) for i,_ in L]); we=tev/tev.sum()*5; wp=tpp/max(tpp.sum(),1)*5; wsh=tsh/max(tsh.sum(),1)*4; wt=ta/ta.sum()*5
    K=4*3600.
    r=lambda k,m0:np.array([((a[k]+K*m0/3600)/(a['t']+K)*3600 if a else m0) for _,a in L])
    o={}
    o['eo'],o['ed'],o['eo1'],o['ed1'],o['ego'],o['egd']=(we@I); o['po']=wp@Q[:,0]; o['pd']=wsh@Q[:,1]; o['pog']=wp@Q[:,4]
    o['ix']=wt@r('ix',.55); o['a1']=wt@r('a1',.5); o['a2']=wt@r('a2',.4); o['fin']=wt@(r('ix',.55)*(np.array([a['mu'] if a else 1. for _,a in L])-1)); o['pc']=wt@r('pc',.5); o['pdr']=wt@r('pd',.5); o['neuf']=float(np.mean([a is None or a['n']<5 for _,a in L])); return o
HLs={'c':.93,'l':.98}
def team(t,s):
    x=TM.get(t)
    if x is None: x=TM[t]={'s':s,**{h:dict(xf=0,xa=0,bf=0,ba=0,d=0,pf=0,pt=0,ka=0,kt=0,tf=0,ta=0,gf=0,ga=0,n=0,w=0) for h in HLs}}
    if x['s']!=s:
        for h in HLs:
            for k in x[h]: x[h][k]*=.4
        x['s']=s
    return x
def tf(t,s):
    x=team(t,s); o={}
    for h in HLs:
        a=x[h]; n,k=a['n'],6.; m=.0418*48; f=lambda v,mu,kk=k:(v+kk*mu)/(n+kk)-mu
        o[h+'x']=f(a['xf'],2.0)-f(a['xa'],2.0); o[h+'b']=f(a['bf'],2.0)-f(a['ba'],2.0); o[h+'t']=f(a['tf'],2.9)-f(a['ta'],2.9); o[h+'g']=f(a['gf'],2.9)-f(a['ga'],2.9)
        o[h+'pp']=3600*(a['pf']+3*360*.0019)/(a['pt']+3*360)-6.84; o[h+'pk']=3600*(a['ka']+3*360*.0019)/(a['kt']+3*360)-6.84; o[h+'pt']=(a['pt']-a['kt'])/(n+k)/60; o[h+'w']=(a['w']+k*.5)/(n+k)-.5
    o['n']=x['l']['n']; return o
t0=time.time()
for r in G.itertuples(index=False):
    s,j=r.season,r.jour; rec=dict(game=r.game,season=s,date=r.date,home=r.hab,away=r.aab,win=int((r.hs or 0)>(r.as_ or 0)),marge=(r.hs or 0)-(r.as_ or 0),fin=r.fin); ok=True; tj=T[r.game]
    for sd,t,op in(('h',r.H,r.A),('v',r.A,r.H)):
        for k,v in tf(t,s).items(): rec[f'{sd}_{k}']=v
        act=HB.get((r.game,t),[]); prev=LAST.get((t,s))
        for nm,ids in(('r',act),('e',prev if prev else act)):
            L=line(ids,s,(j)//10) if ids else None
            if L is None: ok=False; continue
            for k,v in L.items(): rec[f'{sd}_{nm}_{k}']=v
        gk=start.get((r.game,t)); a=GK.get(gk,[0,0,0]); rec[f'{sd}_gk']=a[0]/(a[1]+40)*2.7; rec[f'{sd}_gkc']=a[0]/(a[1]+120)*2.7; rec[f'{sd}_gn']=min(a[2],100)
        h=hist[t]; lj=h[-1][0] if h else j-5; rec[f'{sd}_rep']=min(j-lj,5); rec[f'{sd}_b2b']=int(j-lj==1); rec[f'{sd}_c4']=sum(1 for q_ in h[-4:] if j-q_[0]<=4); rec[f'{sd}_c7']=sum(1 for q_ in h[-6:] if j-q_[0]<=7)
        try: u=int(str(r.utc)[:3])
        except ValueError: u=-5
        rec[f'{sd}_tz']=abs(u-(h[-1][1] if h else u)) if j-lj<=3 else 0
        rec[f'{sd}_route']=next((i for i,q_ in enumerate(reversed(h)) if q_[2]==1),len(h)) if sd=='v' else 0
        rec[f'{sd}_gb2b']=int(bool(gk is not None and h and h[-1][3]==gk and j-lj==1))
    if ok: rows.append(rec)
    # ---- mise a jour, apres coup
    for t,op,hm in((r.H,r.A,1),(r.A,r.H,0)):
        x=team(t,s); f,a=('xh','xa') if hm else ('xa','xh'); bf,ba=('bh','ba') if hm else ('ba','bh'); pf,pt,ka,kt=('pph','tph','ppa','tpa') if hm else ('ppa','tpa','pph','tph'); c60=48*60/max(tj['dur'],600)
        A_,B_=tot.get((r.game,t),{'xg_cal':0,'goal':0}),tot.get((r.game,op),{'xg_cal':0,'goal':0}); w_=int((r.hs>r.as_)==bool(hm))
        for h_,dc in HLs.items():
            z=x[h_]
            for k in z: z[k]*=dc
            z['n']+=1; z['w']+=w_; z['xf']+=tj[f]*c60; z['xa']+=tj[a]*c60; z['bf']+=tj[bf]*c60; z['ba']+=tj[ba]*c60; z['pf']+=tj[pf]; z['pt']+=tj[pt]; z['ka']+=tj[ka]; z['kt']+=tj[kt]; z['tf']+=A_['xg_cal']; z['ta']+=B_['xg_cal']; z['gf']+=A_['goal']; z['ga']+=B_['goal']
        for q_ in JM.get((r.game,t),[]):
            p=pl(q_.pid,s)
            if p is None: p=P[q_.pid]={'s':s,'a':dict(n=0,te=0,tp=0,ts=0,t=0,ix=0,a1=0,a2=0,pc=0,pd=0,mu=1.)}
            a_=p['a']; mu=a_['mu'] if a_['n']>0 and a_['mu']>.6 else 1.
            for k in a_: a_[k]*=.985
            a_['n']+=1; a_['te']+=q_.toi_ev; a_['tp']+=q_.toi_pp; a_['ts']+=q_.toi_sh; a_['t']+=q_.toi; a_['ix']+=q_.ix; a_['a1']+=q_.A1; a_['a2']+=q_.A2; a_['pc']+=q_.pc; a_['pd']+=q_.pd; a_['mu']=q_.mult if q_.mult==q_.mult and q_.mult else mu
        gk=start.get((r.game,t)); LAST[(t,s)]=HB.get((r.game,t),[]) or LAST.get((t,s))
        try: u=int(str(r.utc)[:3])
        except ValueError: u=-5
        hist[t].append((j,u,hm,gk))
    for (gm,k) in [(r.game,start.get((r.game,t))) for t in(r.H,r.A)]:
        v=gs.get((gm,k))
        if v: a=GK.setdefault(k,[0,0,0]); a[0]=a[0]*.985+v['v']; a[1]=a[1]*.985+v['n']; a[2]+=1
F=pd.DataFrame(rows); F.to_parquet(OUT/f'{NOM}.parquet'); print(F.shape,f'{time.time()-t0:.0f}s'); print(F.groupby('season').win.agg(['size','mean']).round(3).T.to_string()); print(F.isna().sum().sum(),'valeurs manquantes')
