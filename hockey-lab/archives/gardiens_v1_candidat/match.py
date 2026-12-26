"""Gardien mis a jour match par match : quel oubli, quelle prudence, et la confiance de l'entraineur aide-t-elle ? Prevoit chaque match suivant. match.py dev (2014-2019) | conf (2020-2026). Gain = vraisemblance par 10 000 tirs."""
import sys,pathlib,json; MODE=sys.argv[1]; ICI=pathlib.Path(__file__).resolve().parent; R0=ICI.parent; sys.path.insert(0,str(R0/'talent_v1')); from paths import *; import numpy as np,pandas as pd
X=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','goalie','opp','goal','xg_cal','xg_tal','en']); X=X[(X.en==0)&(X.goalie>0)]; l=X.groupby('season')[['goal','xg_tal']].sum(); X['x']=(X.xg_tal*X.season.map(l.goal/l.xg_tal)).clip(.001,.97); X['r']=X.x-X.goal; X['v']=X.x*(1-X.x)
M=pd.concat([pd.read_parquet(MV/f'matchs_{y}.parquet',columns=['game','date']) for y in range(2012,2027)]); G=X.groupby(['game','goalie','opp','season']).agg(r=('r','sum'),v=('v','sum'),n=('r','size')).reset_index().merge(M,on='game'); G['date']=pd.to_datetime(G.date); G=G.sort_values(['date','game']).reset_index(drop=True)
G['princ']=G.n==G.groupby(['game','opp']).n.transform('max'); d=G[G.princ].sort_values('date'); pj=G.groupby('goalie').date.diff().dt.days; G['b2b']=(pj==1)*1.
def part():                                                                    # part des departs de l'equipe dans les 30 derniers matchs, connue avant le match
    o=np.full(len(G),np.nan); H={}
    for i,(g,t,p) in enumerate(zip(G.goalie,G.opp,G.princ)):
        L=H.setdefault(t,[]); o[i]=(sum(a==g for a in L[-30:])+3)/(len(L[-30:])+6)
        if p: L.append(g)
    return o
G['part']=part(); gi=G.goalie.values; r,v=G.r.values,G.v.values; an=(G.date-G.date.min()).dt.days.values
def etat(hl):                                                                  # somme passee, oubli par jours
    S={}; a=np.zeros(len(G)); b=np.zeros(len(G)); k=np.log(2)/hl
    for i,g in enumerate(gi):
        s=S.get(g)
        if s: f=np.exp(-k*(an[i]-s[2])); a[i]=s[0]*f; b[i]=s[1]*f
        S[g]=(a[i]+r[i],b[i]+v[i],an[i])
    return a,b
YR=range(2014,2020) if MODE=='dev' else range(2020,2027); m=G.season.isin(YR).values; gain=lambda t:(t*r-.5*t*t*v); tot=G.n[m].sum(); sc=lambda t:1e4*gain(t)[m].sum()/tot; ST={h:etat(h) for h in(120,250,500,1000,3000)}
def th(h,K,c,cb): a,b=ST[h]; mu=c*(G.part.values-.5)-cb*G.b2b.values; return (a+K*mu)/(b+K)
if MODE=='dev':
    L=[(sc(th(h,K,c,0)),h,K,c,0) for h in ST for K in(50,100,200,400,800) for c in(0,.05,.1,.2,.3)]; 
    for h in ST: print('oubli',h,'jours : sans entraineur',max((round(a,2),K) for a,q,K,c,_ in L if q==h and c==0),'| avec',max((round(a,2),K,c) for a,q,K,c,_ in L if q==h))
    b=max(L); L2=[(sc(th(b[1],b[2],b[3],q)),b[1],b[2],b[3],q) for q in(0,.02,.05,.1,.2)]; print('2 soirs de suite',[(round(a[0],2),a[4]) for a in L2]); b=max(L2); print('CHOIX',b); (ICI/'reglages_match.json').write_text(json.dumps(dict(hl=b[1],K=b[2],c=b[3],b2b=b[4])))
else:
    c=json.loads((ICI/'reglages_match.json').read_text()); t1=th(c['hl'],c['K'],c['c'],c['b2b']); t0=th(c['hl'],c['K'],0,0); rng=np.random.default_rng(5); g=pd.factorize(G.goalie[m])[0]; ng=g.max()+1; nn=np.bincount(g,G.n[m])
    for nm,t in(('note complete contre gardien moyen',gain(t1)),('note sans entraineur contre gardien moyen',gain(t0)),('ajout de l entraineur',gain(t1)-gain(t0))):
        s=np.bincount(g,t[m]); bo=[(lambda i:1e4*s[i].sum()/nn[i].sum())(rng.integers(0,ng,ng)) for _ in range(1000)]; ys=[t[(G.season==y).values].sum()>0 for y in YR]; print(f'{nm:42s} {1e4*s.sum()/nn.sum():+.2f} [{np.percentile(bo,2.5):+.2f};{np.percentile(bo,97.5):+.2f}] saisons {sum(ys)}/{len(ys)}')
    print('pente',round((t1*r)[m].sum()/(t1*t1*v)[m].sum(),2)); q=pd.qcut(t1[m],5,labels=False); z=G[m].assign(q=q,t=t1[m]).groupby('q')[['r','v','n']].sum(); print('buts evites par 100 tirs, du pire au meilleur cinquieme prevu :',(100*z.r/z.n).round(2).tolist())