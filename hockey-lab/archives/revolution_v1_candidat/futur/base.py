"""LE FUTUR DU JEU : valeur d'un instant = P(but pour) et P(but contre) dans les H=40 s, apprise sur les 3 saisons d'avant.
python base.py 2012 2013 ... -> lab/revolution_v1/futur/seg_{y}.parquet (segments 5c5) et act_{y}.parquet (gestes)"""
import sys,pathlib,time,numpy as np,pandas as pd,lightgbm as lgb
R=pathlib.Path(__file__).resolve().parents[2]; L=R/'lab/revolution_v1'; O=L/'futur'; HZ=40
TY=['faceoff','hit','shot-on-goal','missed-shot','blocked-shot','goal','giveaway','takeaway','penalty','stoppage','period-start']; TC={k:i for i,k in enumerate(TY)}
def load(y):
    e=pd.read_parquet(L/f'ev_{y}.parquet'); e=e[(e.per<=3)&e.typ.isin(TY)].reset_index(drop=True)
    p=pd.read_parquet(L/f'pr_{y}.parquet',columns=['game','team','pid']).drop_duplicates(['game','pid']).set_index(['game','pid']).team
    q=pd.Series(p.reindex(pd.MultiIndex.from_arrays([e.game,e.p1])).values,e.index); b=(e.typ=='blocked-shot')&q.notna(); e['inv']=(b&(q!=e.own)).values
    e.loc[b,'own']=q[b].astype('int64')
    e['c']=e.typ.map(TC).astype('int8'); e['s']=np.where(e.own==e.H,1,np.where(e.own==e.A,-1,0)).astype('int8'); e.loc[e.c.isin([9,10]),'s']=0
    # un arret de jeu prend le lieu de la mise au jeu qui suit (connu au sifflet)
    st=(e.c==9)|(e.c==10); nf=e[['x','y']].where(e.c==0); nf=nf.groupby([e.game,e.per]).bfill(limit=4); e.loc[st,['x','y']]=nf[st]
    sg=e.sit.astype(str).str.zfill(4)
    for i,k in enumerate(['ga','na','nh','gh']): e[k]=pd.to_numeric(sg.str[i],errors='coerce').fillna(0).astype('int8')
    z=(e.sit.astype(str)=='0000'); e.loc[z,['ga','na','nh','gh']]=[1,5,5,1]
    gp=e.groupby(['game','per'],sort=False)
    for j in (1,2):
        for k in ('c','s','x'): e[f'{k}{j}']=gp[k].shift(j).astype('float32')
    e['dt']=(e.t-gp.t.shift(1)).astype('float32'); fo=e.t.where(e.c.isin([0,10])); e['tf']=fo.groupby([e.game,e.per]).ffill().astype('float32'); e['key']=e.game%1000000*10000+e.t
    ig=np.flatnonzero(e.c==5); nx=np.searchsorted(ig,np.arange(len(e)),side='right'); ok=nx<len(ig); j=ig[np.minimum(nx,len(ig)-1)]
    same=ok&(e.game.values[j]==e.game.values)&(e.per.values[j]==e.per.values); e['tg']=np.where(same,e.t.values[j],1e9); e['sgo']=np.where(same,e.s.values[j],0); return e
C=['c','act','x','ay','el','us','them','gu','gt','c1','a1','x1','dt','c2','a2','rem','tf']
def feat(A,i,el,s):
    g=lambda k:A[k][i]
    h=s==1; t=g('t')+el
    return np.column_stack([g('c'),g('s')*s,g('x')*s,np.abs(g('y')),np.minimum(el,120),g('nh') if h else g('na'),g('na') if h else g('nh'),g('gh') if h else g('ga'),g('ga') if h else g('gh'),g('c1'),g('s1')*s,g('x1')*s,g('dt'),g('c2'),g('s2')*s,np.minimum(g('per')*1200-t,60),np.minimum(t-g('tf'),90)]).astype('float32')
def arr(e): return {k:e[k].values for k in ['c','s','x','y','t','per','nh','na','gh','ga','c1','s1','x1','dt','c2','s2','tf']}
def train(ys,seed=0,frac=.4):
    rng=np.random.default_rng(seed); XX=[]; YY=[]
    for y in ys:
        e=load(y); A=arr(e); n=len(e); nt=np.where((e.game.shift(-1)==e.game)&(e.per.shift(-1)==e.per),e.t.shift(-1),e.per*1200); gap=np.maximum(nt-e.t.values,0)
        for m in (0,1):
            i=np.flatnonzero((rng.random(n)<frac)&((gap>1)|(m==0))); el=np.zeros(len(i)) if m==0 else np.floor(rng.random(len(i))*gap[i])
            d=e.tg.values[i]-(A['t'][i]+el); hit=(d<=HZ)&(d>=0)
            for s in (1,-1): XX.append(feat(A,i,el,s)); YY.append(hit&(e.sgo.values[i]==s))
    X=np.vstack(XX); Y=np.concatenate(YY).astype('int8'); del XX
    return lgb.train(dict(objective='binary',num_leaves=31,learning_rate=.1,min_data_in_leaf=1000,num_threads=1,verbose=-1,max_bin=127,lambda_l2=10),lgb.Dataset(X,Y,feature_name=C,free_raw_data=True),90)
def val(m,A,i,el):
    el=np.asarray(el,float); return np.column_stack([m.predict(feat(A,i,el,1),num_threads=1),m.predict(feat(A,i,el,-1),num_threads=1)])
def segments(y,e):
    p=pd.read_parquet(L/f'pr_{y}.parquet'); p=p[p.b>p.a].sort_values('game',kind='stable'); H=e.groupby('game').H.first().to_dict(); gs=p.game.values; cut=np.r_[0,np.flatnonzero(np.diff(gs))+1,len(gs)]; out=[]
    P=p[['pid','team','G','a','b']].to_numpy().astype('int64')
    for q in range(len(cut)-1):
        g=gs[cut[q]]
        if g not in H: continue
        z=P[cut[q]:cut[q+1]]; T=np.unique(np.r_[z[:,3],z[:,4],0,1200,2400]); T=T[T<=3600]; a=T[:-1]; M=(z[:,3][None]<=a[:,None])&(z[:,4][None]>a[:,None]); ho=z[:,1]==H[g]; G=z[:,2]==1
        ok=((M&ho&~G).sum(1)==5)&((M&~ho&~G).sum(1)==5)&((M&ho&G).sum(1)==1)&((M&~ho&G).sum(1)==1)
        if not ok.any(): continue
        k=np.flatnonzero(ok); h=[z[(M[k]&w).nonzero()[1],0].reshape(-1,5) for w in (ho&~G,~ho&~G)]; out.append(np.column_stack([np.full(len(k),g),T[k],T[k+1],h[0],h[1]]))
    return pd.DataFrame(np.vstack(out),columns=['game','a','b']+[f'h{i}' for i in range(5)]+[f'v{i}' for i in range(5)])
def run(y):
    t0=time.time(); m=train([k for k in range(y-3,y) if k>=2010]); m.save_model(str(O/f'm_{y}.txt')); t1=time.time()
    e=load(y); A=arr(e); n=len(e); ix=np.arange(n); same=np.r_[False,(e.game.values[1:]==e.game.values[:-1])&(e.per.values[1:]==e.per.values[:-1])]
    af=val(m,A,ix,np.zeros(n)); be=np.full((n,2),np.nan); w=ix[same]; dt=(e.t.values[w]-e.t.values[w-1]).astype(float); be[w]=val(m,A,w-1,dt)
    inc=np.zeros((n,2)); inc[w]=dt[:,None]*(af[w-1]+be[w])/2; I=np.cumsum(inc,0)
    r=np.where(e.tg-e.t<=HZ,e.sgo,0)   # but net reel (local) dans les 40 s APRES le geste
    a=e[['game','per','t','typ','own','s','x','y','sit','hs','as_','p1','p2','inv']].copy(); a['r']=r; a[['afh','afa']]=af; a[['beh','bea']]=be; a.to_parquet(O/f'act_{y}.parquet')
    g=segments(y,e); K=e.key.values; ka=(g.game%1000000*10000+g.a).values; kb=(g.game%1000000*10000+g.b).values
    ia=np.searchsorted(K,ka,side='right')-1; ib=np.searchsorted(K,kb,side='right')-1
    for _ in range(4): ib=np.where((K[ib]==kb)&np.isin(A['c'][ib],[0,10])&(ib>ia),ib-1,ib)
    ok=(ia>=0)&(e.game.values[ia]==g.game.values)&(e.game.values[ib]==g.game.values); g,ia,ib,ka,kb=g[ok].reset_index(drop=True),ia[ok],ib[ok],ka[ok],kb[ok]
    ea=(g.a.values-A['t'][ia]).astype(float); eb=(g.b.values-A['t'][ib]).astype(float); va=val(m,A,ia,ea); vb=val(m,A,ib,eb)
    J=I[ib]+eb[:,None]*(af[ib]+vb)/2-I[ia]-ea[:,None]*(af[ia]+va)/2; vb[(g.b%1200==0).values]=0
    x=pd.read_parquet(R/'lab/xg_v2/xg_final.parquet',columns=['season','game','t','home','goal','xg_cal'],filters=[('season','==',y)]); x['k']=x.game%1000000*10000+x.t; x=x[x.game//10000%100==2].sort_values('k'); kx=x.k.values; la=np.searchsorted(kx,ka,side='right'); lb=np.searchsorted(kx,kb,side='right')
    for nm,q in (('xg',x.xg_cal),('go',x.goal)):
        for t_,f in (('h',1),('a',0)): cs=np.r_[0,np.cumsum(np.where(x.home==f,q,0))]; g[nm+t_]=cs[lb]-cs[la]
    for j,t_ in enumerate('ha'): g['s'+t_]=va[:,j]; g['e'+t_]=vb[:,j]; g['j'+t_]=J[:,j]/HZ
    g['sd']=(e['hs'].values-e['as_'].values)[ia]; f8=g.select_dtypes('float64').columns; g[f8]=g[f8].astype('float32'); g.to_parquet(O/f'seg_{y}.parquet')
    ev=(a.sit=='1551').values; V=af[:,0]-af[:,1]; print(y,'train %.0fs tot %.0fs'%(t1-t0,time.time()-t0),'seg',len(g),'min5c5/match %.1f'%((g.b-g.a).sum()/60/g.game.nunique()),'but/40s reel %.4f prevu %.4f'%((r[ev]!=0).mean(),af[ev].sum(1).mean()),'corr V,r %.4f'%np.corrcoef(V[ev],r[ev])[0,1],'pente %.3f'%np.polyfit(V[ev],r[ev],1)[0],'xg',round(g.xgh.sum()+g.xga.sum()),'J',round(g.ja.sum()+g.jh.sum()),'buts',g.goh.sum()+g.goa.sum(),'inv %.2f'%a.inv[a.typ=='blocked-shot'].mean(),flush=True)
if __name__=='__main__':
    for y in map(int,sys.argv[1:]): run(y)
