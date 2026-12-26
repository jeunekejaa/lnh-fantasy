import json,collections,sys
D=json.load(open(sys.argv[1]));print('updated',D['updated'],'warn',D['warn'][:3])
R=D['roles'];P=[p for t in D['teams'] for p in t['players']]+D['waivers'];sk=[p for p in P if p['grp']!='G']
by=collections.defaultdict(list)
for p in sk:
  r=R.get(str(p.get('id'))) if p.get('id') else None
  if r and p.get('toi') and r['gp']>=3: by[p['nhl']].append(r['toi']/60/p['toi'])
m=sorted((sum(v)/len(v),t) for t,v in by.items()); print('ratio glace récent/saison : pires',[(t,round(x,2)) for x,t in m[:5]],'médiane',round(m[len(m)//2][0],2))
print('« joue blessé »',sum(1 for p in sk if p.get('inj')==1),'sur',len(sk))
F={p['name']:p for p in P}
for n in ['Macklin Celebrini','Kirill Kaprizov','Judd Caulfield','T.J. Hughes','Connor McDavid']: p=F[n]; print(' ',n,'model',round(p['model'],2),'gaf',p.get('gaf'),'inj',p.get('inj'))
for t in D['teams']:
  for p in t['players']:
    if p['name'] in ('Quinn Hughes','Jimmy Snuggerud','Bobby McMann'): print(' ',p['name'],'status',p['status'],'ir',p.get('ir'))
