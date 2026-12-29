import sys,time; t=time.time(); sys.path.insert(0,'/home/claude/hl/revolution_v1'); from banc import *
print(D.shape, time.time()-t); print(D.season.value_counts().sort_index().to_dict())
