"""1) batir : fabrique notation_video.html avec les alignements recents. 2) lire <csv> : taux par 60 min a 5c5, periodes completes seulement ; accord entre 1re et 2e ecoute."""
import sys,json,re,numpy as np,pandas as pd; from pathlib import Path; from paths import *
ICI=Path(__file__).parent
if sys.argv[1]=='batir':
    a=(OUT/'alignements.json').read_text(encoding='utf-8').replace('</','<\\/'); m=(ICI/'modele.html').read_text(encoding='utf-8'); assert m.count('/*ALIGNEMENTS*/{}')==1; (ICI/'notation_video.html').write_text(m.replace('/*ALIGNEMENTS*/{}',a),encoding='utf-8'); print('ok')
else:
    N=pd.read_csv(sys.argv[2],encoding='utf-8-sig',dtype={'date':str}); M=pd.concat([pd.read_parquet(f) for f in sorted(MV.glob('matchs_*.parquet'))[-2:]]); K={(str(r.date),*sorted((r.hab,r.aab))):r.game for r in M.itertuples()}; N['game']=[K.get((d,*sorted((e,a)))) for d,e,a in zip(N.date,N.equipe,N.adversaire)]
    x=N[N.game.isna()][['date','equipe','adversaire']].drop_duplicates(); 
    if len(x): print('Matchs introuvables dans nos donnees (pas encore telecharges, ou mauvaise date) :\n',x.to_string(index=False))
    N=N[N.game.notna()&(N.periode_complete==1)&(N.periode<=3)]
    if not len(N): raise SystemExit('Aucune periode complete a lire.')
    U=N[N.passage==1]; T=[]
    for (g,e),z in U.groupby(['game','equipe']):
        S=pd.read_parquet(MV/f'seq_{int(g)//1000000}.parquet',filters=[('game','==',int(g))]); S=S[(S.nh==5)&(S.na==5)&(S.gh==1)&(S.ga==1)&(S.t0//1200+1).isin(z.periode.unique())]; h=M.loc[M.game==g,'hab'].iloc[0]==e
        for i in range(5): T.append(S.groupby(f'{"h" if h else "a"}{i}').dur.sum())
    T=pd.concat(T).groupby(level=0).sum(); R=U.groupby(['pid','joueur','geste']).size().unstack(fill_value=0).reset_index(); R['min_5c5']=(R.pid.map(T)/60).round(1)
    for c in [c for c in R if c not in('pid','joueur','min_5c5')]: R[c+'_60']=(R[c]*60/R.min_5c5).round(1)
    print(R.sort_values('min_5c5',ascending=False).to_string(index=False)); R.to_csv(ROOT/'donnees_xg/video_joueurs.csv',index=False,encoding='utf-8-sig')
    k=['game','equipe','periode']; d=N[N.passage==2][k].drop_duplicates()
    if len(d): v=N.merge(d,on=k).groupby(k+['pid','geste','passage']).size().unstack(fill_value=0).reindex(columns=[1,2],fill_value=0); print(f'Accord entre les deux ecoutes : {np.minimum(v[1],v[2]).sum()/np.maximum(v[1],v[2]).sum():.0%} (viser 80 % et plus)')
