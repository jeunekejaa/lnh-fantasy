import sys,pathlib,time; H=pathlib.Path(__file__).parent; sys.path.insert(0,str(H.parent)); sys.path.insert(0,str(H)); import mesure as m
M=m.mesures(range(2010,2020)); t=time.time()
from banc import juge,D,key
print('banc charge',round(time.time()-t),'couverture',{k:round(float(v.reindex(key).notna()[(D.season<2020).values].mean()),2) for k,v in list(M.items())[:1]})
for a in sys.argv[1:]:
    n=a.split('+'); t=time.time(); print('==',a); o=juge({k:M[k] for k in n},silence=len(sys.argv)>4)
    if len(sys.argv)>4: print({k:round(float(v),4) for k,v in o.items()},round(time.time()-t),flush=True)
