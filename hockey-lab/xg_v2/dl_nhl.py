"""Telecharge evenements + presences LNH (meme format que scripts/nhl_dl.py). Reprenable : saute ce qui existe deja."""
import gzip, json, os, sys, time, threading, collections
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests
from paths import LAB
OUT=LAB/'nhl_raw'; loc=threading.local()
def get(u,tries=5):
    if not hasattr(loc,'s'): loc.s=requests.Session(); loc.s.headers['User-Agent']='Mozilla/5.0'
    for k in range(tries):
        try:
            r=loc.s.get(u,timeout=40)
            if r.status_code==404: return None
            if r.status_code==429: time.sleep(10*(k+1)); continue
            r.raise_for_status(); return r.json()
        except Exception: time.sleep(2*(k+1))
    raise RuntimeError(u)
def one(g):
    f=OUT/str(g)[:4]/f'{g}.json.gz'
    if f.exists(): return 'deja la'
    try:
        p=get(f'https://api-web.nhle.com/v1/gamecenter/{g}/play-by-play')
        if p is None: return '404'
        if p.get('gameState') not in ('OFF','FINAL'): return 'pas joue'
        sh=get(f'https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId={g}') or {}
        t=f.with_suffix('.tmp')
        with gzip.open(t,'wt',compresslevel=4,encoding='utf-8') as o: json.dump({'pbp':p,'shifts':sh.get('data',[])},o)
        os.replace(t,f); return 'ok' if sh.get('data') else 'ok sans presences'
    except Exception as e: return 'erreur'
if __name__=='__main__':
    tg=pd.read_pickle(LAB/'tg.pkl'); ids=set(tg.gameId.astype(int))
    ids|=set(range(2026020001,2026020601))   # saison en cours : au-dela de la derniere extraction
    ids=sorted(ids,reverse=True)
    for s in {str(g)[:4] for g in ids}: (OUT/s).mkdir(parents=True,exist_ok=True)
    t0=time.time(); c=collections.Counter()
    with ThreadPoolExecutor(16) as ex:
        for i,r in enumerate(ex.map(one,ids),1):
            c[r]+=1
            if i%1000==0: print(i,len(ids),dict(c),f'{time.time()-t0:.0f}s',flush=True)
    print('FINI',dict(c),f'{time.time()-t0:.0f}s')
