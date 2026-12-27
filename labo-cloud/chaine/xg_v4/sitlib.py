"""Situation (code LNH gardien vis., patineurs vis., patineurs loc., gardien loc.) reconstruite a partir des presences.
Utilise pour les matchs ou le situationCode du play-by-play est faux."""
import numpy as np
sec=lambda s:int(s[:-3])*60+int(s[-2:])
def arrays(d):
    p=d['pbp']; H=p['homeTeam']['id']; A=p['awayTeam']['id']
    ab={p['homeTeam'].get('abbrev'):H,p['awayTeam'].get('abbrev'):A}; pos={r['playerId']:r['positionCode'] for r in p.get('rosterSpots',[])}; tm={r['playerId']:r['teamId'] for r in p.get('rosterSpots',[])}
    seen=set(); R={(H,0):[],(H,1):[],(A,0):[],(A,1):[]}
    for s in d.get('shifts',[]):
        try:
            if s.get('typeCode',517)!=517: continue
            k=(s['playerId'],s['period'],s['startTime'])
            if k in seen: continue
            seen.add(k); a=(s['period']-1)*1200+sec(s['startTime']); b=(s['period']-1)*1200+sec(s['endTime']); t_=tm.get(s['playerId']) or ab.get(s.get('teamAbbrev'))
            if b>a and (t_,0) in R: R[(t_,int(pos.get(s['playerId'])=='G'))].append((a,b))
        except (KeyError,TypeError,ValueError): pass
    T=max([b for L in R.values() for a,b in L]+[1])+2
    cnt={}
    for k,L in R.items():
        c=np.zeros(T+1,int)   # c[t] = nb sur la glace dans la seconde ]t-1, t]
        for a,b in L: c[a+1:b+1]+=1
        cnt[k]=c
    return H,A,cnt,T
def code_at(H,A,cnt,T,t,w=2):
    """code a l'instant t : mediane des comptes sur ]t-w, t+w] (filtre les changements de ligne a la volee)."""
    lo=max(1,t-w+1); hi=min(T,t+w)
    if hi<lo: return None
    f=lambda k: int(np.median(cnt[k][lo:hi+1]))
    ag=min(f((A,1)),1); hg=min(f((H,1)),1); ak=min(max(f((A,0)),3),6); hk=min(max(f((H,0)),3),6)
    if ag==1 and ak==6: ak=5   # 6 patineurs + gardien = chevauchement de changement
    if hg==1 and hk==6: hk=5
    return f'{ag}{ak}{hk}{hg}'
def code_past(H,A,cnt,T,t):
    """code a l'instant t, fenetre ]t-6, t] : ne regarde jamais apres le tir (outcome-blind)."""
    lo=max(1,t-5); hi=min(T,t)
    if hi<lo: return None
    f=lambda k: int(np.median(cnt[k][lo:hi+1]))
    ag=min(f((A,1)),1); hg=min(f((H,1)),1); ak=min(max(f((A,0)),3),6); hk=min(max(f((H,0)),3),6)
    if ag==1 and ak==6: ak=5
    if hg==1 and hk==6: hk=5
    return f'{ag}{ak}{hk}{hg}'
def special(c):
    if not c or len(c)!=4 or not c.isdigit(): return None
    ag,ak,hk,hg=map(int,c); return ag==1 and hg==1 and ak!=hk
def fix_codes(d,whole=False):
    """{eventId: code corrige}. whole=True : tout le match prend la situation des presences (play-by-play grossierement faux).
    Sinon, evenement par evenement : quand une seule des deux sources voit un AN, on garde celle qui concorde avec les penalites en cours
    (mineure 120 s, double 240 s, majeure 300 s). N'utilise jamais le resultat d'un tir (outcome-blind)."""
    if not whole: return {},0   # regle evenement par evenement essayee puis rejetee (accord avec la force officielle 99,1 % -> 98,6 %)
    if len(d.get('shifts',[]))<600: return {},0   # presences incompletes : on garde le play-by-play
    P=d['pbp']['plays']; H,A,cnt,T=arrays(d)
    pen=[((e['periodDescriptor']['number']-1)*1200+sec(e['timeInPeriod']),(e.get('details') or {}).get('duration') or 2) for e in P if e['typeDescKey']=='penalty']
    active=lambda t: any(0<=t-tp<=(60*du if du in(2,4,5) else 0) for tp,du in pen)
    out={}; nrep=0
    for e in P:
        if e.get('periodDescriptor',{}).get('periodType')=='SO' or 'timeInPeriod' not in e: continue
        pc=e.get('situationCode')
        if not pc or str(pc).zfill(4)=='0000': continue
        t=(e['periodDescriptor']['number']-1)*1200+sec(e['timeInPeriod']); c=code_past(H,A,cnt,T,t)   # CORRECTION AUDIT 27 dec. (audit/gardiens_xg_ajouts) : fenetre passee ]t-6, t] seulement (la fenetre ]t-2,t+3] voit l'apres-but)
        if c is None: continue
        if whole: out[e['eventId']]=c; nrep+=c!=pc; continue
        sp,ss=special(pc),special(c)
        if sp is not None and sp!=ss:
            a=active(t)
            if (ss and a) or (not ss and not a): out[e['eventId']]=c; nrep+=1
    return out,nrep
