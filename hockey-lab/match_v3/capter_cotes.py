"""Capteur de cotes : une photo horodatee, AJOUT SEULEMENT. Source : fil public partner-game de la LNH (prix du gagnant, total, ecart)."""
import requests,json,datetime as dt; from paths import ROOT
d=requests.get('https://api-web.nhle.com/v1/partner-game/US/now',timeout=30); d.raise_for_status(); d=d.json(); now=dt.datetime.now(dt.timezone.utc); f=ROOT/'registre_cotes.jsonl'; n=0
with open(f,'a',encoding='utf-8') as o:
    for g in d['games']:
        o.write(json.dumps(dict(capture=now.isoformat(timespec='seconds'),maj_source=d['lastUpdatedUTC'],book=d['bettingPartner'].get('name'),game=g['gameId'],debut=g['startTimeUTC'],avant_match=now.isoformat()<g['startTimeUTC'].replace('Z','+00:00'),dom=g['homeTeam']['abbrev'],vis=g['awayTeam']['abbrev'],cotes_dom=g['homeTeam'].get('odds'),cotes_vis=g['awayTeam'].get('odds')),ensure_ascii=False)+'\n'); n+=1
print(n,'matchs notes',now.isoformat(timespec='seconds'),'| avant le match :',sum(now.isoformat()<g['startTimeUTC'].replace('Z','+00:00') for g in d['games']))
