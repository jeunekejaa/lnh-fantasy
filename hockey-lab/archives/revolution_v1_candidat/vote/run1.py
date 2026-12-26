import sys,time,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent)); import mesure as m
t=time.time()
for y in map(int,sys.argv[1:]):
    P,U=m.extrait(y); q=P.groupby(['game','team','isD'])[m.SIT].sum().groupby('isD').mean().round(1); print(y,P.shape,U.groupby('fo').size().value_counts().head(3).to_dict(),round(time.time()-t))
print(q.to_string())
t=time.time(); c=m.cote(y,['ev'],fen=1); print('cote s',round(time.time()-t,1)); c2=m.cote(y,['ev'],fen=1,it=1500); print('convergence max',abs(c-c2).max(),c.nlargest(5).to_dict())
