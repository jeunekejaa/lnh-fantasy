# Tirs non bloques (cadres, rates, buts) avec leurs caracteristiques, a partir des evenements LNH
import json, gzip, glob, os, sys, math
import pandas as pd, numpy as np
from concurrent.futures import ProcessPoolExecutor
L='/home/claude/lab/'
SH={'shot-on-goal','missed-shot','goal'}
def sec(t): m,s=t.split(':'); return int(m)*60+int(s)
def parse(f):
    try: d=json.load(gzip.open(f))
    except Exception: return []
    p=d['pbp']; hid=p.get('homeTeam',{}).get('id'); aid=p.get('awayTeam',{}).get('id'); gid=p.get('id'); season=int(str(gid)[:4])
    # presences : par equipe, listes (debut, fin, joueur) en secondes de match ; positions via rosterSpots
    posof={r.get('playerId'):r.get('positionCode') for r in p.get('rosterSpots',[])}
    teamid={p.get('homeTeam',{}).get('abbrev'):hid, p.get('awayTeam',{}).get('abbrev'):aid}
    SHF={hid:[],aid:[]}
    for x in d.get('shifts',[]):
        try:
            tm=teamid.get(x.get('teamAbbrev')); per_=int(x['period'])
            if tm is None or posof.get(x['playerId'])=='G' or not x.get('startTime') or not x.get('endTime'): continue
            a=(per_-1)*1200+sec(x['startTime']); b=(per_-1)*1200+sec(x['endTime'])
            if b>a: SHF[tm].append((a,b,x['playerId']))
        except Exception: pass
    SHA={k:(np.array([v[0] for v in L_]),np.array([v[1] for v in L_]),np.array([v[2] for v in L_])) for k,L_ in SHF.items()}
    def onice(tm,t):
        A,B,P=SHA[tm]
        if len(A)==0: return None
        m=(A<t)&(B>=t); return [(t-a,P_) for a,P_ in zip(A[m],P[m])]
    out=[]; prev=None; hs=as_=0; lastfo=0; arena=p.get('homeTeam',{}).get('abbrev','?')
    for e in p.get('plays',[]):
        pd_=e.get('periodDescriptor',{}); per=pd_.get('number',0); ptype=pd_.get('periodType','REG')
        if ptype=='SO': break
        t=(per-1)*1200+sec(e.get('timeInPeriod','00:00')); k=e.get('typeDescKey'); de=e.get('details',{}) or {}
        x,y=de.get('xCoord'),de.get('yCoord'); own=de.get('eventOwnerTeamId')
        if k in SH and x is not None and y is not None and own in (hid,aid):
            home=own==hid; sc=str(e.get('situationCode','1551')).zfill(4)
            ag,ask,hsk,hg=int(sc[0]),int(sc[1]),int(sc[2]),int(sc[3])
            sk_for,sk_ag=(hsk,ask) if home else (ask,hsk); goalie_against=(ag if home else hg)
            side=e.get('homeTeamDefendingSide')
            if side in ('left','right'):
                netx= 89 if ((side=='left')==home) else -89
            else:
                z=de.get('zoneCode'); netx=89*np.sign(x) if z=='O' else -89*np.sign(x) if x!=0 else 89
            dx=abs(netx-x); dist=math.hypot(dx,y); ang=math.degrees(math.atan2(abs(y),dx)) if dx>0 else 90.0
            behind=int((netx>0 and x>netx) or (netx<0 and x<netx))
            r=dict(game=gid,season=season,per=per,t=t,home=int(home),shooter=de.get('shootingPlayerId') or de.get('scoringPlayerId'),
                   goalie=de.get('goalieInNetId'),goal=int(k=='goal'),type=de.get('shotType') or 'inconnu',dist=dist,ang=ang,behind=behind,
                   x=x,y=y,sk_for=sk_for,sk_ag=sk_ag,en=int(goalie_against==0),diff=(hs-as_) if home else (as_-hs),ot=int(ptype=='OT'))
            if prev:
                dt=t-prev['t']; r.update(pdt=dt,ptype=prev['k'],psame=int(prev['own']==own),pzone=prev['zone_rel'],
                    pdist=math.hypot((x-prev['x']),(y-prev['y'])) if (prev['x'] is not None and prev['y'] is not None) else np.nan)
            else: r.update(pdt=999,ptype='aucun',psame=0,pzone='?',pdist=np.nan)
            r['rebound']=int(prev is not None and prev['k'] in SH|{'blocked-shot'} and prev['own']==own and r['pdt']<=3)
            r['arena']=arena; r['tfo']=min(t-lastfo,300); r['gsec']=t
            if prev and prev['x'] is not None and prev['y'] is not None:
                pdx=abs(netx-prev['x']); pang=math.degrees(math.atan2(prev['y'],pdx)) if pdx>0 else 90.0; cang=math.degrees(math.atan2(y,dx)) if dx>0 else 90.0
                r['px']=prev['x']*(1 if netx>0 else -1); r['py']=prev['y']; r['dang']=abs(cang-pang) if r['rebound'] else 0.0
                r['speed']=r['pdist']/max(r['pdt'],1) if r['pdt']<999 else 0.0
            else: r['px']=np.nan; r['py']=np.nan; r['dang']=0.0; r['speed']=0.0
            r['xn']=x*(1 if netx>0 else -1); r['yn']=y*(1 if netx>0 else -1)
            oth=aid if home else hid; a_=onice(own,t); b_=onice(oth,t)
            if a_ and b_:
                ta=[v[0] for v in a_]; tb=[v[0] for v in b_]
                r.update(s_avg=np.mean(ta),s_max=max(ta),s_min=min(ta),d_avg=np.mean(tb),d_max=max(tb),d_min=min(tb),rest_diff=np.mean(tb)-np.mean(ta),
                         s_F=sum(1 for v in a_ if posof.get(v[1]) in ('C','L','R')),d_F=sum(1 for v in b_ if posof.get(v[1]) in ('C','L','R')),
                         shooter_toi=next((v[0] for v in a_ if v[1]==r['shooter']),np.nan),has_shift=1)
            else: r.update(s_avg=np.nan,s_max=np.nan,s_min=np.nan,d_avg=np.nan,d_max=np.nan,d_min=np.nan,rest_diff=np.nan,s_F=np.nan,d_F=np.nan,shooter_toi=np.nan,has_shift=0)
            r['rush']=int(prev is not None and r['pdt']<=4 and prev['zone_rel'] in ('N','D_own'))
            out.append(r)
        if k=='goal':
            if own==hid: hs+=1
            elif own==aid: as_+=1
        if k=='faceoff': lastfo=t
        z=de.get('zoneCode'); rel='?'
        if z=='N': rel='N'
        elif z in ('O','D'): rel='O' if z=='O' else 'D_own'
        if k not in ('stoppage','period-start','period-end','game-end','delayed-penalty'):
            prev=dict(t=t,k=k,own=own,x=x,y=y,zone_rel=rel)
    return out
if __name__=='__main__':
    os.makedirs(L+'xg_parts',exist_ok=True)
    for sd in sorted(os.listdir(L+'nhl_raw')):
        fs=sorted(glob.glob(L+f'nhl_raw/{sd}/*.json.gz'))
        with ProcessPoolExecutor(2) as ex: rows=[r for part in ex.map(parse,fs,chunksize=40) for r in part]
        df=pd.DataFrame(rows); del rows
        for c in df.columns:
            if df[c].dtype=='float64': df[c]=df[c].astype('float32')
        df.to_pickle(L+f'xg_parts/{sd}.pkl'); print(sd,len(df),flush=True); del df
    s=pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(L+'xg_parts/*.pkl'))],ignore_index=True); s.to_pickle(L+'xg_shots.pkl'); print(s.shape)
