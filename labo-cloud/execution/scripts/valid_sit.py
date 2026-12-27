"""Validation de la correction de situation : accord de la force des buts avec la force officielle (landing), avant/apres, par saison."""
import sys; sys.path.insert(0,'/home/claude/scripts/execution')
import json,gzip,glob,pandas as pd
from concurrent.futures import ProcessPoolExecutor
from sitlib import fix_codes
from scan_sit import stren
L='/home/claude/lab/'; W=set(json.load(open(L+'xg_v4/situation_corrigee.json')))
def one(f):
    g=int(f.split('/')[-1][:10]); y=f.split('/')[-2]; d=json.load(gzip.open(f,'rt')); H=d['pbp']['homeTeam']['id']
    fx,nrep=fix_codes(d,g in W); gl={e['eventId']:e for e in d['pbp']['plays'] if e['typeDescKey']=='goal'}
    a=b=n=sp=0
    try: ld=json.load(gzip.open(f'{L}nhl_landing/{y}/{g}.json.gz','rt'))
    except FileNotFoundError: ld={'scoring':[]}
    for per in ld['scoring']:
        if per['periodDescriptor'].get('periodType')=='SO': continue
        for q in per['goals']:
            e=gl.get(q.get('eventId'))
            if not e: continue
            home=(e.get('details') or {}).get('eventOwnerTeamId')==H; s=q.get('strength'); n+=1
            a+=stren(e.get('situationCode'),home)==s; b+=stren(fx.get(e['eventId'],e.get('situationCode')),home)==s; sp+=s!='ev'
    return dict(game=g,season=int(y),n=n,nonev=sp,ok_avant=a,ok_apres=b,ev_remplaces=nrep,entier=g in W)
if __name__=='__main__':
    fs=sorted(glob.glob(L+'nhl_raw/20*/*.json.gz'))
    with ProcessPoolExecutor(2) as ex: D=pd.DataFrame(list(ex.map(one,fs,chunksize=40)))
    D.to_csv(L+'xg_v4/valid_situation.csv',index=False)
    G=D.groupby('season').agg(matchs=('game','size'),entiers=('entier','sum'),evt_remplaces=('ev_remplaces','sum'),buts=('n','sum'),avant=('ok_avant','sum'),apres=('ok_apres','sum'))
    G['avant']=(G.avant/G.buts).round(4); G['apres']=(G.apres/G.buts).round(4); print(G.to_string())
