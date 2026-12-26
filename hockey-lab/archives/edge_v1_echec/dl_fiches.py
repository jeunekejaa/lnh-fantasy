"""Fiche EDGE seulement, 2025-26 puis 2026-27, UNE requete a la fois ; obeit aux demandes de ralentir (Retry-After). Reprend ou il etait rendu."""
import time,json,requests,pandas as pd; from paths import *
R=OUT/'brut'; D=pd.read_parquet(V1/'portrait.parquet',columns=['pid','season']); J=[(p,y) for y in(2025,2026) for p in D.pid[D.season==y] if not (R/f'd_{p}_{y}.json').exists()]; s=requests.Session(); pause=1.0; ok=non=lim=suite=err=0; t0=time.time(); print('a prendre',len(J),flush=True)
for i,(p,y) in enumerate(J):
    while True:
        try: r=s.get(f'https://api-web.nhle.com/v1/edge/skater-detail/{p}/{y}{y+1}/2',timeout=20)
        except requests.RequestException: err+=1; r=None; break
        if r.status_code!=429: suite=0; break
        lim+=1; suite+=1; a=r.headers.get('Retry-After',''); w=min(int(a) if a.isdigit() else 60*suite,600)
        if suite>4: raise SystemExit(f'ARRET : la LNH refuse encore apres {suite} pauses ; ok {ok}')
        pause=min(pause*1.3,4); print(f'pause demandee : {w}s (Retry-After={a!r}), nouveau rythme {pause:.1f}s',flush=True); time.sleep(w+1)
    if r is not None:
        if r.status_code==200: json.loads(r.text); (R/f'd_{p}_{y}.json').write_text(r.text,encoding='utf-8'); ok+=1
        elif r.status_code==404: non+=1
        else: err+=1; print('code',r.status_code,p,y,flush=True)
        if err>15: raise SystemExit('ARRET : trop d erreurs')
    if i%100==99: print(i+1,f'ok {ok} absents {non} erreurs {err} {time.time()-t0:.0f}s',flush=True)
    time.sleep(pause)
print('FINI ok',ok,'absents',non,'erreurs',err,'pauses',lim,f'{time.time()-t0:.0f}s')
