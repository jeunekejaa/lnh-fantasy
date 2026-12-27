"""Construit, a partir des evenements bruts LNH : (1) une ligne par tir non bloque, (2) une ligne par joueur-match (temps de glace par situation).
Regle : une variable de tir n'utilise QUE ce qui precede le tir. Interdits : minuteries de penalite, passes, suite du jeu."""
import gzip, json, math, sys, time
from bisect import bisect_left
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from paths import LAB, OUT
from sitlib import fix_codes
# matchs dont le situationCode du play-by-play est grossierement faux (surtout 2019-20) : situation reconstruite a partir des presences (execution/arbitre_sit.py)
WHOLE=set(json.load(open(OUT/'situation_corrigee.json'))) if (OUT/'situation_corrigee.json').exists() else set()
SHOT={'shot-on-goal','missed-shot','goal'}
SKIP={'stoppage','period-start','period-end','game-end','delayed-penalty','shootout-complete','game-official','early-intermission-start','early-intermission-end'}
sec=lambda s:int(s[:-3])*60+int(s[-2:])
NP=4
def parse(f):
    d=json.load(gzip.open(f,'rt',encoding='utf-8')); p=d['pbp']; gid=p['id']; H=p['homeTeam']['id']; A=p['awayTeam']['id']; season=gid//1000000
    ab={p['homeTeam'].get('abbrev'):H,p['awayTeam'].get('abbrev'):A}; pos={r['playerId']:r['positionCode'] for r in p.get('rosterSpots',[])}; tm={r['playerId']:r['teamId'] for r in p.get('rosterSpots',[])}
    plays=[e for e in sorted(p['plays'],key=lambda e:(e['periodDescriptor']['number'],sec(e['timeInPeriod']),e.get('sortOrder',0))) if e.get('periodDescriptor',{}).get('periodType')!='SO']
    # sens de l'attaque a domicile par periode : vote des zones (robuste meme quand l'API ne donne pas le cote)
    vote={}
    for e in plays:
        q=e.get('details') or {}; x=q.get('xCoord'); z=q.get('zoneCode'); o=q.get('eventOwnerTeamId')
        if x and z in('O','D') and e['typeDescKey']!='blocked-shot' and abs(x)>25: vote[e['periodDescriptor']['number']]=vote.get(e['periodDescriptor']['number'],0)+(1 if x>0 else -1)*(1 if z=='O' else -1)*(1 if o==H else -1)
    # presences
    seen=set(); S={H:[],A:[]}; G={H:[],A:[]}
    for s in d.get('shifts',[]):
        try:
            if s.get('typeCode',517)!=517: continue
            k=(s['playerId'],s['period'],s['startTime']); 
            if k in seen: continue
            seen.add(k); a=(s['period']-1)*1200+sec(s['startTime']); b=(s['period']-1)*1200+sec(s['endTime']); t_=tm.get(s['playerId']) or ab.get(s.get('teamAbbrev'))
            if b>a and t_ in S: (G if pos.get(s['playerId'])=='G' else S)[t_].append((a,b,s['playerId']))
        except (KeyError,TypeError,ValueError): pass
    AR={k:(np.array([v[0] for v in L]),np.array([v[1] for v in L]),[v[2] for v in L]) for k,L in S.items()}
    def ice(t_,t):
        a,b,i=AR[t_]
        if not len(a): return []
        return [(t-a[j],i[j]) for j in np.flatnonzero((a<t)&(b>=t))]
    FX=fix_codes(d,True)[0] if gid in WHOLE else {}
    rows=[]; hist=[]; hs=as_=0; lastfo=0; fozone=0; code0=None; tcode=0; lastN={H:0,A:0}; sa_t={H:[],A:[]}; att={H:[],A:[]}; segs=[]; tprev=0
    for e in plays:
        pdn=e['periodDescriptor']['number']; t=(pdn-1)*1200+sec(e['timeInPeriod']); k=e['typeDescKey']; q=e.get('details') or {}; k='tir-court' if k=='missed-shot' and q.get('reason')=='short' else k; o=q.get('eventOwnerTeamId'); x,y=q.get('xCoord'),q.get('yCoord'); c=str(FX.get(e.get('eventId')) or e.get('situationCode') or '').zfill(4)
        if c!='0000' and len(c)==4:
            if t>tprev: segs.append((tprev,t,c)); tprev=t
            if c!=code0: code0=c; tcode=hist[-1]['t'] if hist else t
        sgH=1 if vote.get(pdn,1)>0 else -1
        if k in SHOT and x is not None and y is not None and o in(H,A) and code0:
            home=o==H; opp=A if home else H; sg=sgH if home else -sgH; X,Y=x*sg,y*sg; dx=89-X
            ag,ak,hk,hg=map(int,code0); r=dict(game=gid,season=season,per=pdn,t=t,tper=t-(pdn-1)*1200,home=int(home),team=o,opp=opp,shooter=q.get('scoringPlayerId') or q.get('shootingPlayerId'),goalie=q.get('goalieInNetId'),goal=int(k=='goal'),ev=k,
                type=q.get('shotType') or 'inconnu',X=X,Y=Y,dist=math.hypot(dx,Y),ang=math.degrees(math.atan2(abs(Y),dx)),sk_for=hk if home else ak,sk_ag=ak if home else hk,en=int((ag if home else hg)==0),own_en=int((hg if home else ag)==0),
                pshoot=hist[-1]['p'] if hist else 0,diff=(hs-as_)*(1 if home else -1),ot=int(e['periodDescriptor'].get('periodType')=='OT'),tfo=t-lastfo,fox=fozone*sg,tstate=t-tcode,arena=p['homeTeam'].get('abbrev'))
            for i in range(NP):
                if i<len(hist) and hist[-1-i]['per']==pdn:
                    h=hist[-1-i]; r[f'k{i}']=h['k']; r[f'same{i}']=int(h['o']==o); r[f'dt{i}']=t-h['t']; r[f'x{i}']=h['x']*sg if h['x'] is not None else np.nan; r[f'y{i}']=h['y']*sg if h['y'] is not None else np.nan
                else: r[f'k{i}']='aucun'; r[f'same{i}']=0; r[f'dt{i}']=999; r[f'x{i}']=r[f'y{i}']=np.nan
            # derniere action hors de la zone offensive : approxime l'entree de zone
            z=next((h for h in reversed(hist) if h['per']==pdn and h['x'] is not None and h['x']*sg<25),None)
            r['tzone']=t-z['t'] if z else 999; r['zx']=z['x']*sg if z else np.nan; r['zsame']=int(z['o']==o) if z else 0
            for w in(5,15,40): r[f'att{w}']=len(att[o])-bisect_left(att[o],t-w)
            r['gw60']=len(sa_t[opp])-bisect_left(sa_t[opp],t-60); r['gw300']=len(sa_t[opp])-bisect_left(sa_t[opp],t-300); r['gtot']=len(sa_t[opp]); r['glast']=t-sa_t[opp][-1] if sa_t[opp] else 999
            for n,tid in(('F',o),('A',opp)):
                L=ice(tid,t); ages=[v[0] for v in L]; r[f'n{n}']=len(L); r[f'nf{n}']=sum(pos.get(v[1])!='D' for v in L)
                r[f'age{n}']=np.mean(ages) if ages else np.nan; r[f'max{n}']=max(ages) if ages else np.nan; r[f'min{n}']=min(ages) if ages else np.nan
                if n=='F': r['sage']=next((v[0] for v in L if v[1]==r['shooter']),np.nan)
                for i in range(6): r[f'{n}{i}']=L[i][1] if i<len(L) else 0
            rows.append(r)
        if k=='faceoff': lastfo=t; fozone=x or 0
        if k in SHOT or k=='blocked-shot':
            if o in att: att[o].append(t)
        if k in('shot-on-goal','goal') and o in(H,A): sa_t[A if o==H else H].append(t)
        if k=='goal': hs+=o==H; as_+=o==A
        if k not in SKIP: hist.append(dict(t=t,k=k,o=o,x=x,y=y,per=pdn,p=q.get('shootingPlayerId') or q.get('scoringPlayerId') or 0))
    # temps de glace par situation (domicile vs visiteur)
    T=int(max([b for L in AR.values() for b in L[1]]+[tprev,1])); st=np.zeros(T+1,int)
    for a,b,c in segs: st[a+1:b+1]=int(c)
    ag,ak,hk,hg=st//1000,st//100%10,st//10%10,st%10; full=(ag==1)&(hg==1)
    cum={H:{},A:{}}
    for tid,(m,n) in {H:(hk,ak),A:(ak,hk)}.items():
        for nm,mask in dict(ev=full&(m==5)&(n==5),pp=full&(m>n),sh=full&(m<n)).items(): cum[tid][nm]=np.cumsum(mask)
    pg={}
    for tid in(H,A):
        for a,b,i in S[tid]:
            r=pg.setdefault(i,dict(game=gid,season=season,date=p['gameDate'],pid=i,team=tid,opp=A if tid==H else H,home=int(tid==H),pos=pos.get(i),toi=0,toi_ev=0,toi_pp=0,toi_sh=0)); r['toi']+=b-a
            for nm in('ev','pp','sh'): v=cum[tid][nm]; r['toi_'+nm]+=int(v[min(b,T)]-v[min(a,T)])
    # points officiels (utilises UNIQUEMENT comme resultat a predire, jamais comme variable de tir)
    pts={}
    for e in plays:
        if e['typeDescKey']=='goal':
            q=e.get('details') or {}
            for nm,key in(('G','scoringPlayerId'),('A1','assist1PlayerId'),('A2','assist2PlayerId')):
                if q.get(key): pts[(q[key],nm)]=pts.get((q[key],nm),0)+1
    for i,r in pg.items():
        for nm in('G','A1','A2'): r[nm]=pts.get((i,nm),0)
    return rows,list(pg.values())
def safe(f):
    try: return parse(f)
    except Exception as e: return ('ERR',f'{f.name}: {e!r}')
if __name__=='__main__':
    import os
    for y in map(int,sys.argv[2:]):
        if (OUT/f'tirs_{y}.parquet').exists() and (OUT/f'jm_{y}.parquet').exists() and not os.environ.get('FORCE'): print(y,'deja fait',flush=True); continue
        t0=time.time(); fs=sorted((LAB/'nhl_raw'/str(y)).glob('*.json.gz'))
        if not fs: print(y,'aucun match brut, saute',flush=True); continue
        with ProcessPoolExecutor(int(sys.argv[1])) as ex: R=list(ex.map(safe,fs,chunksize=20))
        bad=[r for r in R if r[0]=='ERR']; R=[r for r in R if r[0]!='ERR']
        s=pd.DataFrame([x for r in R for x in r[0]]); g=pd.DataFrame([x for r in R for x in r[1]])
        s['shooter']=pd.to_numeric(s.shooter).fillna(0).astype('int64'); s['goalie']=pd.to_numeric(s.goalie).fillna(0).astype('int64')
        for c in s.select_dtypes('float64'): s[c]=s[c].astype('float32')
        s.to_parquet(OUT/f'tirs_{y}.parquet'); g.to_parquet(OUT/f'jm_{y}.parquet')
        ok=s.nF.eq(s.sk_for)&s.nA.eq(s.sk_ag)
        print(y,'matchs',len(fs),'erreurs',len(bad),bad[:2],'tirs',len(s),'buts',s.goal.sum(),'| presences exactes: but',round(ok[s.goal==1].mean(),3),'non-but',round(ok[s.goal==0].mean(),3),'| sans presences',round((s.nF==0).mean(),4),f'{time.time()-t0:.0f}s',flush=True)
