import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent)); import mesure as m, numpy as np, pandas as pd
rng=np.random.default_rng(1); c=m.cotes()
def ci(f,n,B=1000): b=[f(rng.integers(0,n,n)) for _ in range(B)]; return f'{f(np.arange(n)):+.3f} [{np.percentile(b,2.5):+.3f};{np.percentile(b,97.5):+.3f}]'
# 1) joueurs echanges : la cote reliee predit-elle mieux la part de glace dans la NOUVELLE equipe ? (<=2019)
Z=[]
for y in range(2012,2019):
    q=m.part(y+1); a=m.part(y); t0=a.groupby(['pid','team']).size().reset_index(name='n').sort_values('n').drop_duplicates('pid',keep='last').set_index('pid').team
    q=q.assign(g=q.groupby(['game','team','isD']).ngroup()); q['part']=q.ev/q.groupby('g').ev.transform('mean')
    for n in('calme','brut_calme'):
        th=c[n].xs(y,level='season').reindex(q.pid).fillna(-.25).values; q['p_'+n]=th-pd.Series(np.exp(th),q.index).groupby(q.g).transform('mean').pipe(np.log)
    q['seul_brut']=c.brut_calme.xs(y,level='season').reindex(q.pid).values; q['v0']=t0.reindex(q.pid).values
    z=q[q.v0.notna()&(q.v0!=q.team)].groupby(['pid','isD','team']).agg(part=('part','mean'),l=('p_calme','mean'),b=('p_brut_calme','mean'),s=('seul_brut','mean'),n=('part','size')).reset_index(); z['y']=y; Z.append(z[z.n>=20])
Z=pd.concat(Z); print('echanges',len(Z))
for d in(0,1):
    z=Z[Z.isD==d]; A=np.log(z.part.values); X={k:z[k].values for k in'lbs'}; co=lambda x,i:np.corrcoef(x[i],A[i])[0,1]
    print('D' if d else 'A','relie',round(co(X['l'],np.arange(len(z))),3),'non relie + coequipiers',round(co(X['b'],np.arange(len(z))),3),'part brute',round(co(X['s'],np.arange(len(z))),3),'| relie - non relie',ci(lambda i:co(X['l'],i)-co(X['b'],i),len(z)),'| relie - part brute',ci(lambda i:co(X['l'],i)-co(X['s'],i),len(z)))
# 2) le respect adverse existe-t-il ? fiabilite pair/impair et d'une saison a l'autre (2010-2019)
r=pd.concat([m.duel(y) for y in range(2010,2020)]); pos=pd.concat([m.part(y).groupby(['pid','season']).isD.max() for y in range(2010,2020)]).reindex(r.index)
v=lambda S,N:r[S]/r[N]; NN=r[[f'N_calme_{d}{l}' for d in'FD' for l in(0,1)]].min(axis=1); ok=NN>=250
for dn in'FD':
    paire=v(f'S2_{dn}1',f'N2_{dn}1')-v(f'S2_{dn}0',f'N2_{dn}0'); imp=(r[f'S_calme_{dn}1']-r[f'S2_{dn}1'])/(r[f'N_calme_{dn}1']-r[f'N2_{dn}1'])-(r[f'S_calme_{dn}0']-r[f'S2_{dn}0'])/(r[f'N_calme_{dn}0']-r[f'N2_{dn}0'])
    full=v(f'S_calme_{dn}1',f'N_calme_{dn}1')-v(f'S_calme_{dn}0',f'N_calme_{dn}0'); nx=full.copy(); nx.index=pd.MultiIndex.from_arrays([nx.index.get_level_values(0),nx.index.get_level_values(1)-1]); nx=nx.reindex(full.index); cal=c.calme.reindex(full.index); ptg=(c.protege-c.pousse).reindex(full.index)
    for d in(0,1):
        k=ok&(pos==d); kk=k&nx.notna()&ok.reindex(nx.index).fillna(False)
        print('adversaires',dn,'| joueurs','D' if d else 'A',int(k.sum()),'moitie-moitie',round(paire[k].corr(imp[k]),3),'an-an',round(full[kk].corr(nx[kk]),3),'avec cote calme',round(full[k].corr(cal[k]),3),'avec protege-pousse',round(full[k].corr(ptg[k]),3),'ecart-type',round(full[k].std(),4))
        lv1,lv0=v(f'S_calme_{dn}1',f'N_calme_{dn}1')[k],v(f'S_calme_{dn}0',f'N_calme_{dn}0')[k]; hi=cal[k]>=cal[k].quantile(.8)
        D=(lv1-lv0)[hi].values; print('    premiers 20 % : qualite adverse quand eux decident',round(lv1[hi].mean(),4),'quand non',round(lv0[hi].mean(),4),'ecart',ci(lambda i:D[i].mean(),len(D)))
M=m.mesures(range(2010,2020)); nom=pd.read_parquet(m.O/'noms.parquet').nom if (m.O/'noms.parquet').exists() else None
print({k:round(M['vote_enjeu'].corr(M[k]),2) for k in M})
