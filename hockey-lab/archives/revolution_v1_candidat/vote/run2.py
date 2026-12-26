import sys,time,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent)); import mesure as m, numpy as np
t=time.time()
for y in range(2010,2027): m.extrait(y); print(y,round(time.time()-t),end=' ',flush=True)
c=m.cotes(); print('cotes',c.shape,round(time.time()-t))
for y in range(2010,2027): m.duel(y)
print('duels',round(time.time()-t))
M=m.mesures()
for k,v in M.items(): print(k,len(v),round(v.std(),4),int(v.isna().sum()),end=' ; ')
