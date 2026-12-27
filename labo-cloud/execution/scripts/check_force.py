"""Compare, but par but, la force officielle (nhl_landing strength) au situationCode du play-by-play (nhl_raw). Matchs ou >=1 but pp/sh officiel est code 5c5 partout."""
import json,gzip,glob,collections,sys
from concurrent.futures import ProcessPoolExecutor
L='/home/claude/lab/'
def one(f):
    g=int(f.split('/')[-1][:10]); y=f.split('/')[-2]
    try: ld=json.load(gzip.open(f'{L}nhl_landing/{y}/{g}.json.gz'))
    except Exception: return g,None
    d=json.load(gzip.open(f)); P=d['pbp']['plays']
    codes=collections.Counter(p.get('situationCode') for p in P if p.get('periodDescriptor',{}).get('periodType')!='SO')
    pb={p['eventId']:p.get('situationCode') for p in P if p['typeDescKey']=='goal'}
    off=[(q.get('strength'),q.get('eventId')) for per in ld['scoring'] if per['periodDescriptor'].get('periodType')!='SO' for q in per['goals']]
    nonev=[s for s,e in off if s in('pp','sh')]
    mism=sum(1 for s,e in off if s in('pp','sh') and pb.get(e)=='1551')
    return g,(len(nonev),mism,len(codes))
if __name__=='__main__':
    ys=sys.argv[1:]
    fs=sorted(f for y in ys for f in glob.glob(f'{L}nhl_raw/{y}/*.json.gz'))
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(one,fs,chunksize=50))
    out={}
    for g,r in R:
        if r and r[0]>0 and r[1]==r[0]: out.setdefault(g//1000000,[]).append((g,r))
    for s,v in sorted(out.items()): print(s,len(v),v[:3])
    print('sans landing',sum(r is None for g,r in R))
    json.dump({str(g):r for g,r in R if r},open('/tmp/force_check.json','w'))
