"""Le gardien invisible. Construit, par gardien et par match, des mesures au-dela de l'arret.
Chaque mesure = (somme des ecarts r_<nom>, poids n_<nom>) : ecart = ce qui est arrive moins ce qui est attendu pour des situations identiques la meme saison.
construire() ecrit gm_{y}.parquet ; mesures() rend un dict nom -> Series (pid, season), 2010-2026. Rien n'est juge ici."""
import pathlib,sys; import numpy as np,pandas as pd
ICI=pathlib.Path(__file__).resolve().parent; R0=ICI.parent.parent; EV=R0/'lab'/'revolution_v1'; OUT=EV/'gardiens'; XGF=R0/'lab'/'xg_v2'/'xg_final.parquet'
def _cell(v,*k):
    """moyenne par cellule, tiree vers la moyenne generale (20 cas)"""
    g=pd.Series(v).groupby([np.asarray(q) for q in k]); return ((g.transform('sum')+20*np.nanmean(v))/(g.transform('count')+20)).values
def _presence(y):
    p=pd.read_parquet(EV/f'pr_{y}.parquet'); return p[p.G].sort_values('a')
def table(y,xg=None):
    d=pd.read_parquet(EV/f'ev_{y}.parquet').reset_index(drop=True); d['i']=np.arange(len(d)); p=_presence(y)
    for c,T in(('gH','H'),('gA','A')):                                          # gardien de chaque equipe a l'instant de l'evenement
        L=d[['i','game','t',T]].rename(columns={T:'team'}).sort_values('t')
        q=pd.merge_asof(L,p[['game','team','pid','a','b']],left_on='t',right_on='a',by=['game','team'],allow_exact_matches=False)
        q['pid']=np.where(q.b>=q.t,q.pid,0); d[c]=q.set_index('i').pid.reindex(d.i).fillna(0).astype('int64').values
    g,t,ty=d.game.values,d.t.values,d.typ.values.astype(str); loc=(d.own==d.H).values; rz=d.reason.values.astype(str)
    un=np.isin(ty,['shot-on-goal','missed-shot','goal']); s5=(d.sit=='1551').values; diff=(d.hs-d.as_).values; zx=d.x.values
    dt=np.r_[0,np.diff(t)]; dt[np.r_[True,g[1:]!=g[:-1]]]=0; dt=np.clip(dt,0,120)*s5       # temps a 5 contre 5
    avec=xg is not None and len(xg)>0; xga=np.zeros(len(d)); w=np.where(un)[0]
    if avec:
        k=xg.drop_duplicates(['game','t','shooter']).set_index(['game','t','shooter']).xg_cal
        xga[w]=k.reindex(pd.MultiIndex.from_arrays([g[w],t[w],d.p1.values[w]])).fillna(0).values
    R=[]; blk=ty=='blocked-shot'; dedans=np.isin(ty,['faceoff','hit','giveaway','takeaway','shot-on-goal','missed-shot','blocked-shot','goal'])
    for c,T,home in(('gH','H',1),('gA','A',0)):
        contre=un&(loc!=bool(home)); b=blk&((zx<0) if home else (zx>0)); zd=(zx<-25) if home else (zx>25); zo=(zx>25) if home else (zx<-25)
        moi=(d.p1.values==d[c].values)&(d[c].values>0)
        e=pd.DataFrame(dict(game=g,goalie=d[c].values,team=d[T].values,opp=d['A' if home else 'H'].values,home=home,sc=np.clip(diff if home else -diff,-2,2),toi=dt,
            tent=(contre|b)&s5,tir=contre&s5,xga=xga*(contre&s5),bloc=b&s5,zd=dt*(zd&dedans),zo=dt*(zo&dedans),
            g_perte=moi&(ty=='giveaway'),g_vol=moi&(ty=='takeaway'),g_pun=moi&(ty=='penalty'),g_passe=(d.p2.values==d[c].values)&(d[c].values>0)&(ty=='goal')))
        R.append(e[e.goalie>0].groupby(['game','goalie','team','opp','home','sc'],as_index=False).sum())
    e=pd.concat(R,ignore_index=True); noms=['tent','tir','xga','bloc','zd','zo','g_perte','g_vol','g_pun','g_passe']
    if not avec: noms.remove('xga')
    for m in noms:                                                              # par heure, a pointage et patinoire egaux
        a=e.groupby(['home','sc'])[[m,'toi']].transform('sum'); e['r_'+m]=3600*(e[m]-a[m]/a.toi.clip(lower=1)*e.toi)
    G=e.groupby(['game','goalie','team','opp','home'])[['toi']+['r_'+m for m in noms]].sum(); G=G[G.toi>0]
    for m in noms: G['n_'+m]=G.toi
    w=np.where(un&(d.goalie.values>0))[0]; own=d.own.values; H=d.H.values[w]    # un tir non bloque a la fois
    s=pd.DataFrame(dict(game=g[w],goalie=d.goalie.values[w],home=(own[w]!=H).astype(int))); s['team']=np.where(s.home==1,H,d.A.values[w]); s['opp']=own[w]
    sx=np.where(own[w]==H,zx[w],-zx[w]); yy=d.y.values[w]; dist=np.nan_to_num(np.hypot(89-sx,yy),nan=35)
    kd=np.digitize(dist,[8,12,17,23,30,37,45,55,66]); ka=np.digitize(np.nan_to_num(np.abs(np.degrees(np.arctan2(yy,89-sx)))),[15,35,55])
    att=np.array([(int(q[2])-int(q[1])) if len(q)==4 and q.isdigit() else 0 for q in d.sit.values[w].astype(str)]); ks=np.sign(np.where(own[w]==H,att,-att))
    pr=np.maximum(w-1,0); suite=((g[pr]==g[w])&(own[pr]==own[w])&un[pr]&(t[w]-t[pr]<=3)).astype(int); K=(kd,ka,ks,suite)
    but,rate,arr=[ty[w]==q for q in('goal','missed-shot','shot-on-goal')]; f=lambda c:np.where(c,1.,0.); tous=np.ones(len(w),bool)
    n=np.minimum(w+1,len(d)-1); gel=(ty[n]=='stoppage')&(g[n]==g[w])&(t[n]-t[w]<=2)&np.isin(rz[n],['goalie-stopped-after-sog','puck-frozen'])
    xg5,xg15,r3,pour,sort=[np.zeros(len(w)) for _ in range(5)]; fini=np.zeros(len(w),bool); cote=np.where(s.home==1,-1,1)
    for j in range(1,13):                                                       # evenements suivants, jusqu'au premier arret de jeu
        q=np.minimum(w+j,len(d)-1); de=t[q]-t[w]; ok=(g[q]==g[w])&~fini&(de<=20)&~np.isin(ty[q],['stoppage','period-end','faceoff','penalty','game-end']); fini|=~ok
        meme=un[q]&(own[q]==own[w])&ok; xg5+=xga[q]*(meme&(de<=5)); xg15+=xga[q]*(meme&(de<=15)); r3=np.maximum(r3,meme&(de<=3)); pour+=xga[q]*(un[q]&(own[q]!=own[w])&ok)
        sort=np.maximum(sort,(zx[q]*cote<25)&ok)
    M=dict(gel=(f(gel),arr),reb3=(r3,arr),xg5=(xg5,arr),xg15=(xg15,arr),pour=(pour,arr),reb_libre=(r3,arr&~gel),sortie=(sort,arr&~gel),rate=(f(rate),tous),
        rate_haut=(f(rate&(rz[w]=='over-net')),tous),poteau=(f(rate&np.isin(rz[w],['goalpost','hit-crossbar','hit-left-post','hit-right-post'])),tous),
        dist5=(dist,ks==0),but_cadre=(f(but),~rate),but_tous=(f(but),tous))
    if not avec: [M.pop(k) for k in('xg5','xg15','pour')]
    for nm,(v,q) in M.items():
        r=np.zeros(len(w)); r[q]=v[q]-(v[q].mean() if nm=='dist5' else _cell(v[q],*[z[q] for z in K])); s['r_'+nm]=r; s['n_'+nm]=q*1.
    z=s.groupby(['game','goalie','team','opp','home'])[[c for c in s if c[:2] in('r_','n_')]].sum(); return G.join(z,how='outer').fillna(0).reset_index().assign(season=y)
def construire(ys=range(2010,2027)):
    X=pd.read_parquet(XGF,columns=['season','game','t','shooter','xg_cal'])
    for y in ys: a=table(y,X[X.season==y]); a.to_parquet(OUT/f'gm_{y}.parquet'); print(y,len(a),flush=True)
def lire(ys): return pd.concat([pd.read_parquet(OUT/f'gm_{y}.parquet') for y in ys],ignore_index=True)
def mesures(ys=range(2010,2027),mini=300):
    """moyenne par gardien-saison de chaque ecart (NaN sous mini arrets), deux patinoires confondues"""
    a=lire(ys).rename(columns={'goalie':'pid'}); noms=[c[2:] for c in a if c[:2]=='r_']; S=a.groupby(['pid','season'])[[c for c in a if c[:2] in('r_','n_')]].sum(); S=S[S.n_gel>=mini]
    return {m:(S['r_'+m]/S['n_'+m].replace(0,np.nan)).dropna() for m in noms}
if __name__=='__main__': construire(range(int(sys.argv[1]),int(sys.argv[2])))
