"""Table commune : lab/revolution_v1/ev_{saison}.parquet (tous les evenements) et pr_{saison}.parquet (toutes les presences). x,y : tournes pour que l'equipe LOCALE attaque toujours vers x>0. t = secondes depuis le debut du match."""
import gzip,json,pathlib,sys; from concurrent.futures import ProcessPoolExecutor; import pandas as pd
R=pathlib.Path(__file__).resolve().parent.parent; O=R/'lab/revolution_v1'; sec=lambda s:int(s[:-3])*60+int(s[-2:])
def un(f):
    d=json.load(gzip.open(f,'rt',encoding='utf-8')); p=d['pbp']; g=p['id']; H,A=p['homeTeam']['id'],p['awayTeam']['id']; tm={r['playerId']:(r['teamId'],r['positionCode']) for r in p.get('rosterSpots',[])}; ab={p['homeTeam'].get('abbrev'):H,p['awayTeam'].get('abbrev'):A}
    P=[e for e in sorted(p['plays'],key=lambda e:(e['periodDescriptor']['number'],sec(e['timeInPeriod']),e.get('sortOrder',0))) if e['periodDescriptor'].get('periodType')!='SO']; v={}
    for e in P:
        q=e.get('details') or {}; x,z,o=q.get('xCoord'),q.get('zoneCode'),q.get('eventOwnerTeamId')
        if x and z in('O','D') and e['typeDescKey']!='blocked-shot' and abs(x)>25: n=e['periodDescriptor']['number']; v[n]=v.get(n,0)+(1 if x>0 else -1)*(1 if z=='O' else -1)*(1 if o==H else -1)
    E=[]; h=a=0
    for e in P:
        q=e.get('details') or {}; n=e['periodDescriptor']['number']; s=1 if v.get(n,1)>0 else -1; x,y=q.get('xCoord'),q.get('yCoord'); k=e['typeDescKey']; o=q.get('eventOwnerTeamId')
        p1=next((q[c] for c in('winningPlayerId','hittingPlayerId','scoringPlayerId','shootingPlayerId','committedByPlayerId','playerId') if q.get(c)),0); p2=next((q[c] for c in('losingPlayerId','hitteePlayerId','blockingPlayerId','drawnByPlayerId','assist1PlayerId') if q.get(c)),0)
        E.append((g,n,(n-1)*1200+sec(e['timeInPeriod']),k,o or 0,H,A,x*s if x is not None else None,y*s if y is not None else None,q.get('zoneCode'),str(e.get('situationCode') or '').zfill(4),h,a,p1,p2,q.get('goalieInNetId') or 0,q.get('reason')))
        if k=='goal': h+=o==H; a+=o==A
    S=set()
    for s in d.get('shifts',[]):
        try:
            if s.get('typeCode',517)!=517: continue
            b=(s['period']-1)*1200; i=s['playerId']; t=tm.get(i,(ab.get(s.get('teamAbbrev')),None)); a0,b0=b+sec(s['startTime']),b+sec(s['endTime'])
            if b0>a0 and t[0]: S.add((g,t[0],i,t[1]=='G',a0,b0))
        except(KeyError,TypeError,ValueError): pass
    return E,sorted(S)
def an(y):
    E,S=[],[]
    for f in sorted((R/f'lab/nhl_raw/{y}').glob('*.gz')):
        try: e,s=un(f); E+=e; S+=s
        except Exception as x: print(f.name,repr(x)[:80])
    pd.DataFrame(E,columns='game per t typ own H A x y zone sit hs as_ p1 p2 goalie reason'.split()).to_parquet(O/f'ev_{y}.parquet'); pd.DataFrame(S,columns='game team pid G a b'.split()).to_parquet(O/f'pr_{y}.parquet'); return y,len(E),len(S)
if __name__=='__main__':
    O.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(6) as X: [print(r,flush=True) for r in X.map(an,range(2010,2027))]