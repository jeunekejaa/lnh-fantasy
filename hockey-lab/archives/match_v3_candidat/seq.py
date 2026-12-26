"""Sequences a joueurs constants (qui est sur la glace, duree, xG et buts des deux cotes) + penalites et faits par joueur. 100 % donnees LNH + xG maison."""
import gzip,json,sys,time; from concurrent.futures import ProcessPoolExecutor
import numpy as np,pandas as pd
from paths import LAB,XG,OUT
sec=lambda s:int(s[:-3])*60+int(s[-2:])
def parse(a):
    f,sh=a; d=json.load(gzip.open(f,'rt',encoding='utf-8')); p=d['pbp']; gid=p['id']; H,A=p['homeTeam']['id'],p['awayTeam']['id']
    pos={r['playerId']:r['positionCode'] for r in p['rosterSpots']}; tm={r['playerId']:r['teamId'] for r in p['rosterSpots']}; S=set()
    for s in d['shifts']:
        try:
            if s.get('typeCode',517)==517:
                o=(s['period']-1)*1200; x,y=o+sec(s['startTime']),o+sec(s['endTime'])
                if y>x and s['playerId'] in tm: S.add((x,y,s['playerId']))
        except (KeyError,TypeError,ValueError): pass
    rows=[]
    if S:
        S=sorted(S); st=np.array([s[0] for s in S]); en=np.array([s[1] for s in S]); B=np.unique(np.r_[st,en]); pid=[s[2] for s in S]
        t,hm,g,x=sh if sh is not None else (np.array([]),)*4; k=np.searchsorted(B,t,side='left')-1 if len(t) else np.array([],int)
        for i in range(len(B)-1):
            on=[pid[j] for j in np.flatnonzero((st<=B[i])&(en>=B[i+1]))]; h=sorted({q for q in on if tm[q]==H and pos[q]!='G'}); w=sorted({q for q in on if tm[q]==A and pos[q]!='G'}); gh=any(tm[q]==H and pos[q]=='G' for q in on); ga=any(tm[q]==A and pos[q]=='G' for q in on)
            if not(3<=len(h)<=6 and 3<=len(w)<=6): continue
            m=k==i; d0=int(g[(t<=B[i])&(hm==1)].sum()-g[(t<=B[i])&(hm==0)].sum()) if len(t) else 0
            rows.append([gid,B[i],B[i+1]-B[i],len(h),len(w),int(gh),int(ga),d0,x[m&(hm==1)].sum() if len(t) else 0,x[m&(hm==0)].sum() if len(t) else 0,g[m&(hm==1)].sum() if len(t) else 0,g[m&(hm==0)].sum() if len(t) else 0]+(h+[0]*6)[:6]+(w+[0]*6)[:6])
    pen=[(gid,(e.get('details') or {}).get('committedByPlayerId') or 0,(e.get('details') or {}).get('drawnByPlayerId') or 0,(e.get('details') or {}).get('eventOwnerTeamId') or 0) for e in p['plays'] if e['typeDescKey']=='penalty' and (e.get('details') or {}).get('duration')==2]
    dress=[(gid,p['gameDate'],r['teamId'],int(r['teamId']==H),r['playerId'],r['positionCode']) for r in p['rosterSpots']]
    fin=dict(game=gid,date=p['gameDate'],start=p.get('startTimeUTC'),H=H,A=A,hab=p['homeTeam']['abbrev'],aab=p['awayTeam']['abbrev'],hs=p['homeTeam'].get('score'),as_=p['awayTeam'].get('score'),fin=(p.get('gameOutcome') or {}).get('lastPeriodType'),venue=p.get('venue',{}).get('default'),utc=p.get('venueUTCOffset'))
    return rows,pen,dress,fin
if __name__=='__main__':
    X=pd.read_parquet(XG/'xg_final.parquet',columns=['season','game','t','home','goal','xg_cal'])
    C=['game','t0','dur','nh','na','gh','ga','dif','xh','xa','bh','ba']+[f'h{i}' for i in range(6)]+[f'a{i}' for i in range(6)]
    for y in map(int,sys.argv[1:]):
        t0=time.time(); sh={g:(z.t.values,z.home.values,z.goal.values,z.xg_cal.values) for g,z in X[X.season==y].groupby('game')}; fs=sorted((LAB/f'nhl_raw/{y}').glob('*.json.gz'))
        with ProcessPoolExecutor(7) as ex: R=list(ex.map(parse,[(f,sh.get(int(f.name[:10]))) for f in fs],chunksize=20))
        s=pd.DataFrame([r for q in R for r in q[0]],columns=C); s.to_parquet(OUT/f'seq_{y}.parquet'); pd.DataFrame([r for q in R for r in q[1]],columns=['game','com','drw','team']).to_parquet(OUT/f'pen_{y}.parquet'); pd.DataFrame([r for q in R for r in q[2]],columns=['game','date','team','home','pid','pos']).to_parquet(OUT/f'hab_{y}.parquet'); pd.DataFrame([q[3] for q in R]).to_parquet(OUT/f'matchs_{y}.parquet')
        e=s[(s.nh==5)&(s.na==5)&(s.gh==1)&(s.ga==1)]; z=X[X.season==y]; print(y,len(fs),'seq',len(s),'5c5 min/match',round(e.dur.sum()/60/len(fs),1),'xG capte',round((s.xh.sum()+s.xa.sum())/z.xg_cal.sum(),4),'xG/60 5c5',round(3600*(e.xh.sum()+e.xa.sum())/2/e.dur.sum(),2),f'{time.time()-t0:.0f}s',flush=True)
