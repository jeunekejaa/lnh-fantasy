# Presences a partir des rapports officiels HTML de temps de jeu (TH = domicile, TV = visiteur), format identique a l'API shiftcharts
import re, json, gzip, os, time, urllib.request
ROW=re.compile(r'\|(\d+)\|(\d|OT)\|(\d+:\d\d) / \d+:\d\d\|(\d+:\d\d) / \d+:\d\d\|(\d+:\d\d)')
def fetch(u):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40) as r:
                return r.status, r.read().decode('utf-8','ignore')
        except urllib.error.HTTPError as e: return e.code, ''
        except Exception: time.sleep(2*(k+1))
    return None, ''
def mmss(s): m,x=s.split(':'); return int(m)*60+int(x)
def fmt(v): return f'{v//60:02d}:{v%60:02d}'
def parse_report(html):
    out=[]; idx=[m.start() for m in re.finditer('class="playerHeading',html)]+[len(html)]
    for a,b in zip(idx[:-1],idx[1:]):
        blk=re.sub(r'\s+',' ',re.sub(r'\|\s*(\|\s*)+','|',re.sub(r'<[^>]+>','|',html[a:b].replace('&nbsp;',' '))))
        h=re.match(r'class="playerHeading[^>]*?>?\s*\|?\s*(?:[^>]*>)?\s*(\d+)\s+([^|]+)\|',blk)
        h=h or re.search(r'>(\d+)\s+([^|]+)\|',blk)
        if not h: continue
        num=int(h.group(1)); name=h.group(2).strip()
        for m in ROW.finditer(blk):
            per=4 if m.group(2)=='OT' else int(m.group(2))
            out.append(dict(num=num,name=name,period=per,start=mmss(m.group(3)),end=mmss(m.group(4)),dur=mmss(m.group(5))))
    return out
def html_shifts(gid, pbp):
    s=int(str(gid)[:4]); code=str(gid)[4:]
    roster={(r['teamId'],r['sweaterNumber']):r['playerId'] for r in pbp.get('rosterSpots',[]) if r.get('sweaterNumber') is not None}
    res=[]; info={}
    for side,pre in (('homeTeam','TH'),('awayTeam','TV')):
        tid=pbp[side]['id']; ab=pbp[side]['abbrev']
        st,html=fetch(f'https://www.nhl.com/scores/htmlreports/{s}{s+1}/{pre}{code}.HTM'); info[pre]=st
        if st!=200 or not html: return None, info
        rows=parse_report(html); miss=0
        for r in rows:
            pid=roster.get((tid,r['num']))
            if pid is None: miss+=1; continue
            res.append(dict(playerId=pid,teamAbbrev=ab,period=r['period'],startTime=fmt(r['start']),endTime=fmt(r['end'])))
        info[pre+'_rows']=len(rows); info[pre+'_sans_id']=miss
    return res, info
