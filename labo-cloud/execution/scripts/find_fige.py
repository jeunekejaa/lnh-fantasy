"""Liste des matchs dont le situationCode du play-by-play est fige (critere de inventaire.py) -> lab/xg_v4/situation_figee.json"""
import json, gzip, glob, sys
from concurrent.futures import ProcessPoolExecutor
L='/home/claude/lab/'
def one(f):
    d=json.load(gzip.open(f)); P=d['pbp'].get('plays',[])
    pen=sum(p['typeDescKey']=='penalty' for p in P); scs={p.get('situationCode') for p in P if p.get('periodDescriptor',{}).get('periodType')!='SO'}
    return int(f.split('/')[-1][:10]), pen>2 and len(scs-{None,'0101','1010'})<=1
if __name__=='__main__':
    fs=sorted(glob.glob(L+'nhl_raw/20*/*.json.gz'))
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(one,fs,chunksize=50))
    bad=sorted(g for g,b in R if b)
    import collections; print(collections.Counter(g//1000000 for g in bad))
    import os; os.makedirs(L+'xg_v4',exist_ok=True); json.dump(bad,open(L+'xg_v4/situation_figee.json','w'))
