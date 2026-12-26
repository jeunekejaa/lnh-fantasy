import numpy as np,pandas as pd,json,glob
from mesure import *
M=mesures(); s=M['etat_laisse_centre'].dropna(); c=s.groupby(level=1).size(); print(len(M),'mesures ; joueurs par saison',c.to_dict())
nm={}
for f in glob.glob(str(R/'donnees/nhl_stats/*.json')):
    try:
        v=json.load(open(f,encoding='utf-8')); v=v.get('data',v) if isinstance(v,dict) else v
        for r in v:
            if isinstance(r,dict) and 'skaterFullName' in r: nm[r['playerId']]=r['skaterFullName']
    except Exception: pass
q=brut(); e=q.e30.xs(2019,level=1); a=s.xs(2019,level=1); a=a[e.reindex(a.index)>15000].sort_values(); print('etat laisse centre 2019 (cumul) haut',[(nm.get(p,p),round(v,4)) for p,v in a.tail(5)[::-1].items()],'bas',[(nm.get(p,p),round(v,4)) for p,v in a.head(5).items()])
r=pd.concat([pd.read_parquet(O/f'r_{y}.parquet') for y in range(2012,2020)]).set_index(['pid','season']); k=q[(q.e30>15000)&(q.index.get_level_values(1)<2020)]; h=(k.ae0+k.ae20+k.ae40+k.ae60)/3600; n=((r.off-r.dfs)*3600).reindex(k.index)
print('sur la glace : sd net xG/60 %.3f, heures %.1f, sd xG/saison %.1f'%(n.std(),h.median(),(n*h).std()),'| heritage heures %.1f'%(k.e30.median()/3600))
