import sys,pathlib,json; Q=sys.argv[1]; ICI=pathlib.Path(__file__).resolve().parent; I0=ICI; GV=ICI.parent/'gardiens_v1'; __file__=str(GV/'match.py'); src=(GV/'match.py').read_text(encoding='utf-8').split("G['part']=part()")[0]; sys.argv=['x','dev']; exec(src); ICI=I0
hm=pd.concat([pd.read_parquet(MV/f'matchs_{y}.parquet',columns=['game','H','hab','venue']) for y in range(2012,2027)]).drop_duplicates('game').set_index('game'); G['H']=G.game.map(hm.H).values; G=G[G.H.notna()].reset_index(drop=True); G['A']=G.H.astype(int); G.loc[G.A==59,'A']=68; loc=(G.opp==G.H).values      # loc : tirs des VISITEURS sur le gardien local
r,v=G.r.values,G.v.values; an=(G.date-G.date.min()).dt.days.values; ga=G.game.values
def et(cle,hl,rr,vv):                                                          # etat AVANT le match (les deux lignes d'un meme match lisent le meme passe)
    S={}; a=np.zeros(len(G)); b=np.zeros(len(G)); k=np.log(2)/hl; att={}
    for i,c in enumerate(cle):
        s=S.get(c)
        if s and s[3]==ga[i]: p=s[4]
        else: p=(s[0],s[1],s[2]) if s else (0.,0.,an[i])
        f=np.exp(-k*(an[i]-p[2])); a[i],b[i]=p[0]*f,p[1]*f; n0,n1=(s[0],s[1]) if s and s[3]==ga[i] else (a[i],b[i]); S[c]=(n0+rr[i],n1+vv[i],an[i],ga[i],p)
    return a,b
YR=range(2014,2020) if Q=='dev' else range(2020,2027); m=G.season.isin(YR).values; N=G.n.values; ar=G.A.values; ge=lambda t:t*r-.5*t*t*v; sc=lambda t,k=m:1e4*ge(t)[k].sum()/N[k].sum()
def et2(hl,K,q): a,b=et(ar,hl,r*q,v*q); return a/(b+K)
if Q=='dev':
    L=[(sc(et2(h,K,1.)),h,K) for h in(60,120,250,500,1000) for K in(10,25,50,100,200)]; L.sort(reverse=True); print('arena, meilleurs :',[(round(a,2),h,K) for a,h,K in L[:6]]); _,h,K=L[0]; ph=et2(h,K,1.); r1=r-ph*v; M_=[(sc(ph+(lambda a,b:a/(b+k))(*et(G.goalie.values,hl,r1,v))),hl,k) for hl in(120,250,500,1000) for k in(100,200,400,800)]; M_.sort(reverse=True); print('arena seule',round(sc(ph),2),'+ gardien',[(round(a,2),x,k) for a,x,k in M_[:3]]); (ICI/'reglages.json').write_text(json.dumps(dict(h=h,K=K,hg=M_[0][1],Kg=M_[0][2])))
g_=json.loads((ICI/'reglages.json').read_text()); h,K=g_['h'],g_['K']; ph=et2(h,K,1.); r1=r-ph*v; a,b=et(G.goalie.values,g_['hg'],r1,v); th=a/(b+g_['Kg']); a0,b0=et(G.goalie.values,250,r,v); t0=a0/(b0+200); pl=et2(h,K,(~loc)*1.); rng=np.random.default_rng(8)
def dire(nm,t,ref,k,cle):
    e=(ge(t)-(ge(ref) if ref is not None else 0))[k]; c=pd.factorize(cle[k])[0]; n=c.max()+1; s=np.bincount(c,e); w=np.bincount(c,N[k]); bo=[(lambda i:1e4*s[i].sum()/w[i].sum())(rng.integers(0,n,n)) for _ in range(1000)]; ys=[e[(G.season.values[k]==y)].sum()>0 for y in YR]; print(f'{Q} {nm:52s} {1e4*e.sum()/N[k].sum():+.2f} [{np.percentile(bo,2.5):+.2f};{np.percentile(bo,97.5):+.2f}] saisons {sum(ys)}/{len(ys)}')
dire('1 xG + arena contre xG',ph,None,m,ar); dire('2 biais des tirs locaux -> tirs des visiteurs',pl,None,m&loc,ar); dire('3 gardien ajoute apres arena',ph+th,ph,m,G.goalie.values); dire('  ancienne note de gardien contre xG',t0,None,m,G.goalie.values); print('pente arena',round((ph*r)[m].sum()/(ph*ph*v)[m].sum(),2),'| pente gardien corrige',round((th*(r-ph*v))[m].sum()/(th*th*v)[m].sum(),2))
if Q=='conf':
    z=G[G.season==2026]; f=.5**((G.date.max()-G.date).dt.days/h); s=pd.DataFrame(dict(A=ar,a=r*f,b=v*f)).groupby('A').sum(); ph_=(s.a/(s.b+K)); ab=dict(zip(hm.H,hm.hab)); t=z.groupby('A')[['r','n']].sum(); o=pd.DataFrame(dict(biais=ph_)).join(t,how='inner'); o['eq']=o.index.map(ab); o['pct']=100*(np.exp(-o.biais)-1); print(o.sort_values('pct')[['eq','pct']].round(1).T.to_string())