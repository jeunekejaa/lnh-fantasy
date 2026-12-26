import json,gzip,glob,os,random,collections
random.seed(1)
for s in sorted(os.listdir('/home/claude/lab/nhl_raw')):
    fs=glob.glob(f'/home/claude/lab/nhl_raw/{s}/*.json.gz'); smp=random.sample(fs,min(40,len(fs)))
    nsh=nxy=nshift=nev=0; empty_shift=0
    for f in smp:
        d=json.load(gzip.open(f)); P=d['pbp'].get('plays',[])
        shots=[p for p in P if p.get('typeDescKey') in ('shot-on-goal','goal','missed-shot','blocked-shot')]
        nsh+=len(shots); nxy+=sum(1 for p in shots if p.get('details',{}).get('xCoord') is not None)
        nshift+=len(d['shifts']); empty_shift+=len(d['shifts'])==0; nev+=len(P)
    print(f'{s}: {len(fs)} matchs | evenements/match {nev/len(smp):.0f} | tentatives/match {nsh/len(smp):.0f} | avec coordonnees {nxy/max(nsh,1):.1%} | presences/match {nshift/len(smp):.0f} | matchs sans presences {empty_shift}/{len(smp)}')
