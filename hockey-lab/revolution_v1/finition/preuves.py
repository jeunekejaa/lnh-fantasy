"""Placebo du trio, intervalles, vitesse EDGE (explication seulement, meme saison), noms 2019."""
import sys,pathlib,json; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent)); from banc import *; from banc import _col
L=R0/'lab/revolution_v1/finition'; M0=pd.read_parquet(L/'mesures.parquet'); M=M0[M0.index.get_level_values(1)<=2019]; X=pd.read_parquet(L/'tirs.parquet'); rng=np.random.default_rng(5)
trio=['role_carriere','tout_flux','imprev_tout']; vr=pd.DataFrame({c:np.asarray(_col(M[c].dropna())) for c in trio},index=key); pid=D.pid.values; dv=D.isD.values.astype(int); fp=pd.Series(dv,pid).groupby(level=0).first(); G=[]
for i in range(40):
    mp={}
    for d in(0,1): u=fp.index[fp==d].values; mp.update(zip(u,rng.permutation(u)))
    q=vr.reindex(pd.MultiIndex.from_arrays([[mp[p] for p in pid],D.season])); G.append(juge({c:pd.Series(q[c].values,key) for c in trio},cas=('finition',),B_=2,silence=True)['finition'])
G=np.array(G); print(f'placebo trio (joueurs echanges) : moyenne {G.mean():+.4f} ecart-type {G.std():.4f} max {G.max():+.4f} ; part >= +0.0034 : {(G>=.0034).mean():.2f}')
Y=X[X.season<=2019]; pos=Y.groupby('shooter').isD.mean()>.5
def paires(q,who,c,c2=None,mn=60):
    c2=c2 or c; a=q.groupby([who,'season'])[[c,c2] if c!=c2 else [c]].mean(); n=q.groupby([who,'season'])[c].count(); a=a[n>=mn]; n=n[n>=mn]; b=a[[c2]].reset_index().assign(season=lambda v:v.season-1).set_index([who,'season']); m=pd.DataFrame({'a':a[c],'na':n}).join(b.rename(columns={c2:'b'}),how='inner').join(n.rename('nb').reset_index().assign(season=lambda v:v.season-1).set_index([who,'season'])); return m
def boot(m,f,B=300):
    ids,inv=np.unique(m.index.get_level_values(0),return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; v=m.values; e=[f(v[np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))])]) for _ in range(B)]; return f'{f(v):.3f} [{np.percentile(e,2.5):.3f};{np.percentile(e,97.5):.3f}] n={len(m)}'
def cv(v): a,na,b,nb=v.T; W=np.sqrt(na*nb); c=np.average((a-np.average(a,weights=W))*(b-np.average(b,weights=W)),weights=W); return 100*np.sign(c)*np.sqrt(abs(c))
def rr(v): a,na,b,nb=v.T; W=np.sqrt(na*nb); a=a-np.average(a,weights=W); b=b-np.average(b,weights=W); return (W*a*b).sum()/np.sqrt((W*a*a).sum()*(W*b*b).sum())
for w in('shooter','goalie'): print('gel, ecart-type vrai en points',w,boot(paires(Y,w,'r_gel'),cv))
att=Y[~pos.reindex(Y.shooter).values]
for c in('r_poteau','r_cadre','r_haut'): print('attaquants',c,'-> finition saison suivante',boot(paires(att,'shooter',c,'but'),rr))
# EDGE 2021-2024, meme saison, attaquants : explication
R=[]
for y in range(2021,2025):
    for p_ in X[X.season==y].shooter.unique():
        q=R0/f'donnees/edge/{p_}_{y}{y+1}.json'
        if q.exists():
            try: R.append((p_,y,json.loads(q.read_text(encoding='utf-8'))['topShotSpeed']['imperial']))
            except Exception: pass
E=pd.DataFrame(R,columns=['shooter','season','v']).set_index(['shooter','season']); a=X[X.season>=2021].assign(loin=lambda q:q.but.where(q.dist>30),pres=lambda q:q.but.where(q.dist<=30)).groupby(['shooter','season']).agg(n=('but','size'),but=('but','mean'),loin=('loin','mean'),pres=('pres','mean'),cadre=('r_cadre','mean'),gel=('r_gel','mean'),isD=('isD','mean')); a=a.join(E,how='inner').query('n>=60'); a=a[a.isD<.5]
print('EDGE, vitesse max, attaquants',len(a),end=' : ')
for c in('but','loin','pres','cadre','gel'): 
    m=a[['v','n',c]].dropna().assign(nb=lambda q:q.n)[['v','n',c,'nb']]; print(c,boot(m,rr,200),end=' | ')
print()
nom={}
for q in sorted((R0/'donnees/nhl_stats').glob('skater_*_2019.json'))+sorted((R0/'donnees/nhl_stats').glob('skater_*20192020.json')):
    try:
        for z in json.loads(q.read_text(encoding='utf-8')): nom[z['playerId']]=z.get('skaterFullName')
    except Exception: pass
s=M['role_carriere'].xs(2019,level=1); n=X[X.season==2019].groupby('shooter').size(); s=s[n.reindex(s.index).fillna(0)>=100].sort_values(); f=lambda q:', '.join(f'{nom.get(i,i)} {v:+.1f}' for i,v in q.items()); print('haut',f(s[::-1][:5])); print('bas',f(s[:5])); print(M0.groupby(level=1).size().to_dict(),len(M0.columns),'colonnes')
