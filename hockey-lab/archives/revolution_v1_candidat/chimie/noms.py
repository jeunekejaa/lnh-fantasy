from mesures import *
import json,glob
Q=mesures(); print({k:len(v) for k,v in list(Q.items())[:1]},sorted(set(Q['mult_xg'].index.get_level_values(1))),'nan',sum(int(v.isna().sum()) for v in Q.values()))
A=annee(2019); t=A['T']>36000
import re
NM={}
for f in glob.glob(str(R/'donnees/nhl_stats/*.json')):
    s=open(f,encoding='utf-8').read()
    for o in re.findall(r'\{[^{}]*skaterFullName[^{}]*\}',s):
        i,n=re.search(r'"playerId": ?(\d+)',o),re.search(r'"skaterFullName": ?"([^"]+)',o)
        if i and n: NM[int(i[1])]=n[1].encode().decode('unicode_escape') if '\\u' in n[1] else n[1]
nom=lambda i:NM.get(i,str(i))
for c in('etouffe_tirs','etouffe_xg','mult_tirs','mult_xg'):
    s=Q[c].xs(2019,level=1).reindex(A.index[t]).sort_values(); print(c,'ecart-type',round(s.std(),4)); print('  haut',[(nom(i),'D' if A.isD[i] else 'A',f'{v:+.1%}') for i,v in s.iloc[::-1][:5].items()]); print('  bas',[(nom(i),'D' if A.isD[i] else 'A',f'{v:+.1%}') for i,v in s[:5].items()])
