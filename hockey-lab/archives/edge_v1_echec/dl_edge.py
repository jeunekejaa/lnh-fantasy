"""EDGE (LNH, public) : fiche, vitesse, tirs, zones par joueur-saison. Reprend ou il etait rendu ; s'arrete si la LNH dit de ralentir. Usage : dl_edge.py [secondes max]"""
import sys,time,json,shutil,threading,requests,pandas as pd; from concurrent.futures import ThreadPoolExecutor; from paths import *
R=OUT/'brut'; R.mkdir(parents=True,exist_ok=True); D=pd.read_parquet(V1/'portrait.parquet',columns=['pid','season']); D=D[D.season>=2021]; fin=time.time()+float(sys.argv[1]); stop=threading.Event(); loc=threading.local()
E={'d':'skater-detail','v':'skater-skating-speed-detail','t':'skater-shot-speed-detail','z':'skater-zone-time'}
for p,y in D.itertuples(index=False):                                       # reutilise ce qui est deja dans donnees/edge
    a=ROOT/f'donnees/edge/{p}_{y}{y+1}.json'; b=R/f'd_{p}_{y}.json'
    if a.exists() and not b.exists(): shutil.copy(a,b)
J=[(k,p,y) for y in sorted(D.season.unique(),reverse=True) for p in D.pid[D.season==y] for k in E if not (R/f'{k}_{p}_{y}.json').exists()]; n={'ok':0,'404':0,'autre':0}
def get(j):
    if stop.is_set() or time.time()>fin: return
    k,p,y=j; s=loc.__dict__.setdefault('s',requests.Session())
    try: r=s.get(f'https://api-web.nhle.com/v1/edge/{E[k]}/{p}/{y}{y+1}/2',timeout=20)
    except requests.RequestException: n['autre']+=1; return
    if r.status_code==200: json.loads(r.text); (R/f'{k}_{p}_{y}.json').write_text(r.text,encoding='utf-8'); n['ok']+=1
    elif r.status_code==404: (R/f'{k}_{p}_{y}.json').write_text('{}'); n['404']+=1
    else:
        n['autre']+=1
        if r.status_code in(429,403,503): stop.set(); print('ARRET, code',r.status_code)
print('a prendre',len(J),flush=True)
with ThreadPoolExecutor(6) as ex: list(ex.map(get,J))
print(n,'reste',sum(not (R/f'{k}_{p}_{y}.json').exists() for k,p,y in J))
