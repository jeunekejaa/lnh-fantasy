"""Statistiques officielles publiques de la LNH (api.nhle.com/stats/rest), une ligne par joueur et par saison -> donnees/nhl_stats/. Reprend ou il est rendu."""
import requests,json,pathlib,sys,time; from concurrent.futures import ThreadPoolExecutor
O=pathlib.Path(__file__).resolve().parent.parent/'donnees/nhl_stats'; B='https://api.nhle.com/stats/rest/en/'; S=requests.Session()
REP=['goalie/summary','goalie/savesByStrength','goalie/daysrest','goalie/startedVsRelieved','goalie/advanced','team/summary','team/faceoffpercentages','team/powerplaytime','team/penaltykilltime','team/goalsforbystrength','team/goalsagainstbystrength','team/goalsforbystrengthgoaliepull','team/goalsagainstbystrengthgoaliepull','skater/puckPossessions','skater/faceoffwins','skater/realtime','skater/penalties']
def un(a):
    rep,y=a; f=O/f"{rep.replace('/','_')}_{y}.json"
    if f.exists() and (y!=2026 or time.time()-f.stat().st_mtime<7200): return 0
    L=[]; k='teamId' if rep[:4]=='team' else 'playerId'; s=f'{y}{y+1}'
    while True:
        for e in range(7):
            r=S.get(B+rep,params=dict(isAggregate='false',isGame='false',sort='[{"property":"%s","direction":"ASC"}]'%k,start=len(L),limit=100,cayenneExp=f'gameTypeId=2 and seasonId<={s} and seasonId>={s}'),timeout=40)
            if r.ok: break
            time.sleep(4*(e+1))
        r.raise_for_status(); j=r.json(); L+=j['data']
        if not j['data'] or len(L)>=j['total']: break
    f.write_text(json.dumps(L),encoding='utf-8'); return len(L)
A=[(r,y) for r in REP for y in range(2012,2027)]
def su(a):
    try: return un(a)
    except Exception as e: return f'{a}: {str(e)[:90]}'
with ThreadPoolExecutor(3) as p: R=list(p.map(su,A))
print(len(A),'fichiers ; lignes',sum(r for r in R if isinstance(r,int)),'; echecs',[r for r in R if not isinstance(r,int)][:5])