# Couche 1 : evenements (play-by-play) et presences (shifts) de chaque match, telles que publiees par la LNH
import json, gzip, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
L='/home/claude/lab/'; OUT=L+'nhl_raw/'
seasons=[int(s) for s in sys.argv[1].split(',')]; deadline=time.time()+float(sys.argv[2]) if len(sys.argv)>2 else 1e18
tg=pd.read_pickle(L+'tg.pkl'); ids=sorted(set(int(g) for g in tg.gameId if int(str(g)[:4]) in seasons and str(g)[4:6]=='02'))
def get(u,tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40) as r: return json.load(r)
        except Exception as e:
            if k==tries-1: return {'_err':str(e)}
            time.sleep(2*(k+1))
def one(g):
    s=str(g)[:4]; d=OUT+s; f=f'{d}/{g}.json.gz'
    if os.path.exists(f) or time.time()>deadline: return 'saute'
    os.makedirs(d,exist_ok=True)
    pbp=get(f'https://api-web.nhle.com/v1/gamecenter/{g}/play-by-play')
    sh=get(f'https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId={g}')
    if '_err' in pbp or '_err' in sh: return 'erreur'
    with gzip.open(f+'.tmp','wt') as o: json.dump({'pbp':pbp,'shifts':sh.get('data',[])},o)
    os.replace(f+'.tmp',f); return 'ok'
t0=time.time()
with ThreadPoolExecutor(12) as ex: res=list(ex.map(one,ids))
import collections; print(seasons,'matchs',len(ids),collections.Counter(res),'en %.0f s'%(time.time()-t0))
