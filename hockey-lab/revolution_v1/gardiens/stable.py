"""Stabilite de chaque mesure, 2010-2019 : saison a saison, pairs/impairs, sans l'arena, chez ceux qui changent d'equipe, contre l'autre gardien du club."""
from mesure import *
a=lire(range(2010,2020)); noms=[c[2:] for c in a if c[:2]=='r_']; a['pi']=a.game%2; a['ng']=a.n_gel; rng=np.random.default_rng(1)
def corr(x,y,w=None):
    ok=np.isfinite(x)&np.isfinite(y); return np.corrcoef(x[ok],y[ok])[0,1] if ok.sum()>15 else np.nan
def moy(b,cles,m,mini):
    S=b.groupby(cles)[['r_'+m,'n_'+m,'ng']].sum(); S=S[S.ng>=mini]; return (S['r_'+m]/S['n_'+m].replace(0,np.nan)).rename('v')
# effets d'arena estimes sur les gardiens VISITEURS seulement, puis retires (bruit connu : ~41 matchs)
eq=a.groupby(['goalie','season']).team.agg(lambda s:s.mode()[0]).rename('eq')
print('mesure      an+1  [IC95]        pair/imp | dom->etr an+1 | change club | reste | vs co-equipier an+1 | ecart-type reel')
for m in noms:
    b=a[a['n_'+m]>0].copy(); v=b[b.home==0].groupby(['opp','season'])[['r_'+m,'n_'+m]].sum(); ar=(v['r_'+m]/(v['n_'+m]+v['n_'+m].mean()/3)).rename('ar'); b['arena']=np.where(b.home==1,b.team,b.opp)
    b=b.merge(ar.rename_axis(['arena','season']).reset_index(),on=['arena','season'],how='left'); b['r_'+m]-=np.where(b.home==1,b.ar.fillna(0),0)*b['n_'+m]    # seulement ses matchs a domicile : a l'etranger les arenas se compensent
    S=moy(b,['goalie','season'],m,500).reset_index(); N=S.assign(season=S.season-1); J=S.merge(N,on=['goalie','season'],suffixes=('','2')).merge(eq.reset_index(),on=['goalie','season']).merge(eq.reset_index().assign(season=lambda q:q.season-1),on=['goalie','season'],suffixes=('','2'))
    r=corr(J.v,J.v2); gs=J.goalie.unique(); ix={g:np.where(J.goalie==g)[0] for g in gs}; bo=[]
    for _ in range(300): q=np.concatenate([ix[g] for g in rng.choice(gs,len(gs))]); bo.append(corr(J.v.values[q],J.v2.values[q]))
    P=moy(b,['goalie','season','pi'],m,250).unstack(); po=corr(P[0].values,P[1].values)
    D=moy(b[b.home==1],['goalie','season'],m,250).reset_index(); E=moy(b[b.home==0],['goalie','season'],m,250).reset_index().assign(season=lambda q:q.season-1); DE=D.merge(E,on=['goalie','season'],suffixes=('','2')); de=corr(DE.v,DE.v2)
    ch=J['eq']!=J['eq2']; rc,rs=corr(J.v[ch].values,J.v2[ch].values),corr(J.v[~ch].values,J.v2[~ch].values)
    T=b.groupby(['team','season','goalie'])[['r_'+m,'n_'+m,'ng']].sum().reset_index(); U=T.groupby(['team','season'])[['r_'+m,'n_'+m,'ng']].transform('sum'); T['v']=T['r_'+m]/T['n_'+m]-(U['r_'+m]-T['r_'+m])/(U['n_'+m]-T['n_'+m]).replace(0,np.nan)
    T=T[(T.ng>=350)&(U.ng-T.ng>=350)]; Q=T.merge(T.assign(season=T.season-1),on=['goalie','season'],suffixes=('','2')); co=corr(Q.v.values,Q.v2.values)
    sd=S.v.std()*np.sqrt(max(r,0)); print(f'{m:10s} {r:+.2f} [{np.nanpercentile(bo,2.5):+.2f};{np.nanpercentile(bo,97.5):+.2f}]  {po:+.2f} | {de:+.2f} | {rc:+.2f} (n{ch.sum()}) | {rs:+.2f} | {co:+.2f} (n{len(Q)}) | {sd:.4f}',flush=True)
