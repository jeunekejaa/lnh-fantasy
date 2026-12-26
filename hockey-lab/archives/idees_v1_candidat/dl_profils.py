"""Parcours avant la LNH (repechage, ligues) : une requete a la fois, obeit aux demandes de ralentir, reprend ou il etait rendu."""
import time,json,requests,pandas as pd; from paths import *
R=OUT/'profils'; R.mkdir(parents=True,exist_ok=True); D=pd.read_parquet(V1/'portrait.parquet',columns=['pid','season','car']); P=[p for p in D.sort_values('car').pid.drop_duplicates() if not (R/f'{p}.json').exists()]; s=requests.Session(); pause=.4; ok=err=suite=0; t0=time.time(); print('a prendre',len(P),flush=True)
for i,p in enumerate(P):
    while True:
        try: r=s.get(f'https://api-web.nhle.com/v1/player/{p}/landing',timeout=20)
        except requests.RequestException: r=None; break
        if r.status_code!=429: suite=0; break
        suite+=1; a=r.headers.get('Retry-After',''); w=int(a) if a.isdigit() else 60*suite
        if suite>4 or w>900: raise SystemExit(f'ARRET : refus repete, ok {ok}')
        pause=min(pause*1.5,4); print(f'pause {w}s, rythme {pause:.1f}s',flush=True); time.sleep(w+1)
    if r is not None and r.status_code==200:
        o=r.json(); (R/f'{p}.json').write_text(json.dumps({k:o.get(k) for k in('playerId','birthDate','draftDetails','heightInCentimeters','weightInKilograms','position','seasonTotals')}),encoding='utf-8'); ok+=1
    else:
        err+=1
        if err>20: raise SystemExit(f'ARRET : trop d erreurs, ok {ok}')
    if i%200==199: print(i+1,'ok',ok,'erreurs',err,f'{time.time()-t0:.0f}s',flush=True)
    time.sleep(pause)
print('FINI ok',ok,'erreurs',err,f'{time.time()-t0:.0f}s')
