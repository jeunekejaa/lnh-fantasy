"""Etape 2 : juge chaque variante sur 2020-2025 (prevoir la saison SUIVANTE). Lit preds.parquet (base_calc.py).
Precision = correlation ponderee (temps 5c5 de la saison suivante) dans chaque saison x position, comme final.py. IC : bootstrap par joueur (200).
Biais systeme : (1) correlation note ~ defense (attaque) 5c5 de son equipe la meme saison ; (2) part de variance de la note entre equipes ;
(3) chez ceux qui changent d'equipe : correlation de l'erreur (reel - prevu) avec l'ancienne equipe (0 = aucun biais d'equipe)."""
import pathlib,itertools,numpy as np,pandas as pd; O=pathlib.Path(__file__).resolve().parent
o=pd.read_parquet(O/'preds.parquet'); ix={(p,s):i for i,(p,s) in enumerate(zip(o.pid,o.season))}
J=[np.array([ix.get((p,s-k),-1) for p,s in zip(o.pid,o.season)]) for k in range(3)]
e=pd.read_parquet('/home/claude/hl/lab/situations_v1/equipes.parquet'); e=e[e.sit=='5v5'].groupby(['team','season'])[['dur','xf','xa']].sum(); e['xa60']=e.xa*3600/e.dur; e['xf60']=e.xf*3600/e.dur
for c in('xa60','xf60'): o['eq_'+c]=e[c].reindex(pd.MultiIndex.from_arrays([o.team,o.season])).values; o['neq_'+c]=e[c].reindex(pd.MultiIndex.from_arrays([o.n_team.fillna(-1).astype(int),o.season+1])).values
def lags(v): a=np.asarray(v,float); return [np.where(j>=0,a[np.maximum(j,0)],np.nan) for j in J]
TJ=lags(o.ctoi)
def mix(v,lam,tw):
    V=lags(v); num=0; den=0
    for l,x,t in zip(lam,V,TJ): ww=l*(np.nan_to_num(t) if tw else 1.)*~np.isnan(x); num=num+ww*np.nan_to_num(x); den=den+ww
    return pd.Series(num/np.where(den>0,den,np.nan),o.index)
def std(v,m,wt): # centre-reduit pondere dans chaque saison x position
    f=pd.DataFrame(dict(v=v[m],w=wt[m],s=o.season[m],d=o.isD[m])); h=[f.s,f.d]; mu=(f.v*f.w).groupby(h).transform('sum')/f.w.groupby(h).transform('sum'); x=f.v-mu; return x/np.sqrt((f.w*x*x).groupby(h).transform('sum')/f.w.groupby(h).transform('sum'))
def corr(p,y,w): return (w*p*y).sum()/np.sqrt((w*p*p).sum()*(w*y*y).sum())
def eta2(v,m): # part de variance de la note expliquee par l'equipe-saison (dans saison x position), ponderee temps de jeu
    f=pd.DataFrame(dict(v=std(v,m,o.ctoi),w=o.ctoi[m],t=o.team[m],s=o.season[m],d=o.isD[m])); mt=(f.v*f.w).groupby([f.s,f.d,f.t]).transform('sum')/f.w.groupby([f.s,f.d,f.t]).transform('sum'); return float((f.w*mt*mt).sum()/(f.w*f.v*f.v).sum())
rng=np.random.default_rng(6)
def juge(k,V,YR=range(2020,2026),ref='rev'):
    ok=o[f'ok_{k}'].astype(bool)&o.season.isin(YR); w=o[f'w_{k}']; y=std(o[f'y_{k}'],ok,w); P={n:std(v,ok,w) for n,v in V.items()}; P={n:v.reindex(y.index) for n,v in P.items()}
    mv=(o.team!=o.n_team)[ok]&o.n_team[ok].notna(); ww=w[ok]; ids,inv=np.unique(o.pid[ok],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; B=[np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(200)]
    L=np.flatnonzero(mv.values); idm,invm=np.unique(o.pid[ok].values[L],return_inverse=True); grm=[L[invm==i] for i in range(len(idm))]; Bm=[np.concatenate([grm[i] for i in rng.integers(0,len(idm),len(idm))]) for _ in range(200)]
    eqc='eq_xa60' if k=='defense' else 'eq_xf60'; eq=o[eqc][ok]; sq=std(o[eqc],ok,o.ctoi).reindex(y.index); R=[]
    for n,p in P.items():
        a=lambda i:corr(p.values[i],y.values[i],ww.values[i]); r=dict(variante=n,precision=a(slice(None)))
        dd=[a(i)-corr(P[ref].values[i],y.values[i],ww.values[i]) for i in B]; r['ecart']=r['precision']-corr(P[ref].values,y.values,ww.values); r['ic']=f'[{np.percentile(dd,2.5):+.3f};{np.percentile(dd,97.5):+.3f}]'
        r['saisons']=sum(corr(p[ok[ok].index][(o.season[ok]==s).values].values,y[(o.season[ok]==s).values].values,ww[(o.season[ok]==s).values].values)>corr(P[ref][(o.season[ok]==s).values].values,y[(o.season[ok]==s).values].values,ww[(o.season[ok]==s).values].values) for s in YR) if n!=ref else '-'
        r['chg_equipe']=a(mv.values); dm=[a(i)-corr(P[ref].values[i],y.values[i],ww.values[i]) for i in Bm]; r['ic_chg']=f'[{np.percentile(dm,2.5):+.3f};{np.percentile(dm,97.5):+.3f}]'
        r['r_equipe']=float(np.corrcoef(p.values,sq.values)[0,1]); r['eta2_eq']=eta2(V[n],ok)
        res=(y-p*r['precision'])[mv]; r['biais_chg']=float(np.corrcoef(res.values,sq[mv].values)[0,1]); R.append(r)
    t=pd.DataFrame(R).set_index('variante'); yy=o[f'y_{k}']; t.loc['(reel saison suiv.)','eta2_eq']=np.nan
    return t,len(mv),int(mv.sum())
G=[(a,b) for a in np.round(np.arange(0,1.01,.1),2) for b in np.round(np.arange(0,1.01,.1),2) if b<=a]
def choisi(k,v,S0=2018):
    """poids (1,a,b) [+ temps de jeu ou non] choisis pour chaque saison test s sur les saisons S0..s-1 seulement"""
    out=pd.Series(np.nan,o.index); ch={}; cache={(a,b,tw):mix(v,(1,a,b),tw) for a,b in G for tw in(0,1)}
    for s in range(2020,2027):
        ok=o[f'ok_{k}'].astype(bool)&o.season.between(S0,s-1); w=o[f'w_{k}']; y=std(o[f'y_{k}'],ok,w)
        best=max(cache,key=lambda c:corr(std(cache[c],ok,w).values,y.values,w[ok].values)); ch[s]=best; m=o.season==s; out[m]=cache[best][m]
    return out,ch
if __name__=='__main__':
    for k in('defense','attaque'):
        b,chb=choisi(k,o[f'rev_{k}']); db,chd=choisi(k,o[f'd_{k}']); print(k,'poids choisis (1,a,b,temps) rev :',{s:tuple(map(float,v)) for s,v in chb.items()},'| talent :',{s:tuple(map(float,v)) for s,v in chd.items()})
        V={'actuelle':o[f'act_{k}'],'rev':o[f'rev_{k}'],'a_66_25_9':mix(o[f'rev_{k}'],(.66,.25,.09),False),'a_66_25_9_tj':mix(o[f'rev_{k}'],(.66,.25,.09),True),'b_choisi':b,'c_entrees3':o[f'c_{k}'],'d_talent':o[f'd_{k}'],'d+b':db,'d+a_tj':mix(o[f'd_{k}'],(.66,.25,.09),True),'iso3_seul':o[f'r{"sd" if k=="defense" else "so"}3'],'iso_1an_seul':o[f'r{"sd" if k=="defense" else "so"}0']}
        t,n,nm=juge(k,V); pd.set_option('display.width',250); print(f'\n== {k} 2020-2025, n={n}, changent d equipe={nm}'); print(t.round(3).to_string(),flush=True)
        t.round(4).to_csv(O/f'resultats_{k}.csv')
        o[f'b_{k}']=b; o[f'db_{k}']=db
    o.to_parquet(O/'preds_mix.parquet')
