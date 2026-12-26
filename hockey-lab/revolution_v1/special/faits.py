from cible import *; import cible,json,glob
isd=D.groupby('pid').isD.first(); rng=np.random.default_rng(4)
def boot(a,b,w,pid,B=300):
    f=lambda i:(w[i]*a[i]*b[i]).sum()/np.sqrt((w[i]*a[i]**2).sum()*(w[i]*b[i]**2).sum()); _,inv=np.unique(pid,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(inv.max()+1)]; return f(slice(None)),[f(np.concatenate([gr[i] for i in rng.integers(0,len(gr),len(gr))])) for _ in range(B)]
cen=lambda q,c:(q[c]-q.groupby(['season','isD'])[c].transform('mean')).values
# contexte
z=[seg(y) for y in range(2016,2020)]; Y=np.concatenate([a['Y'] for a in z]); zz=np.concatenate([a['z'] for a in z]); fo=np.concatenate([a['fo'] for a in z]); de=np.concatenate([a['deb'] for a in z])
for n,m in (('mise au jeu zone off.',fo&(zz==1)),('mise neutre',fo&(zz==0)),('mise zone def.',fo&(zz==-1)),('changement en jeu',~fo),('0-10 s',de<10),('90 s+',de>=90)): print(n,'part %.2f'%(Y[m,0].sum()/Y[:,0].sum()),'tirs/60 %.0f'%(Y[m,6].sum()/Y[m,0].sum()*3600))
# d'une annee a l'autre, brut contre corrige
R_={}
for net in(False,True):
    t=[]
    for y in range(2016,2021): v,s=rel(brut(y,net=net)); t.append(pd.DataFrame(v).assign(s=s))
    t=pd.concat(t).dropna().reset_index(); R_[net]=t.merge(t.assign(season=t.season-1),on=['pid','season'],suffixes=('','_n'))
q=R_[False].merge(R_[True],on=['pid','season'],suffixes=('','_c')); q['isD']=isd.reindex(q.pid).values; q=q.dropna(); w=np.minimum(q.s,q.s_n).values; rng=np.random.default_rng(4); a=boot(cen(q,'tir'),cen(q,'tir_n'),w,q.pid); rng=np.random.default_rng(4); c=boot(cen(q,'tir_c'),cen(q,'tir_n_c'),w,q.pid); print('annee a annee tirs contre relatifs n',len(q),'brut %.3f'%a[0],np.percentile(a[1],[2.5,97.5]).round(2),'corrige %.3f'%c[0],np.percentile(c[1],[2.5,97.5]).round(2),'ecart',np.percentile(np.array(a[1])-c[1],[2.5,97.5]).round(3))
cible.MIN=1800; h=[pd.concat([pd.DataFrame(rel(b)[0]).assign(s=b.dn_sec) for b in (brut(y,lambda z:z['game']%2==e,net=True) for y in range(2017,2021))]) for e in(0,1)]; q=h[0].join(h[1],lsuffix='0',rsuffix='1').dropna().reset_index(); q['isD']=isd.reindex(q.pid).values; q=q.dropna()
for d in(0,1):
    u=q[q.isD==d]; r_,b=boot(cen(u,'tir0'),cen(u,'tir1'),np.minimum(u.s0,u.s1).values,u.pid); pl=lambda r:np.sqrt(max(0,2*r/(1+r))); print('plafond tirs corriges','D' if d else 'A','%.2f'%pl(r_),[round(pl(v),2) for v in np.percentile(b,[2.5,97.5])])
# EDGE : part zone off. en avantage deduite = (tout*sec - egal*sec) / sec avantage, saison 2022
E={}; nom={}
for f in glob.glob(str(R/'donnees/edge/*.json')):
    j=json.load(open(f,encoding='utf-8')); p=j['player']; nom[p['id']]=p['firstName']['default']+' '+p['lastName']['default']; zt=j.get('zoneTimeDetails')
    if f.endswith('_20222023.json') and zt and zt.get('offensiveZonePctg'): E[p['id']]=(zt['offensiveZonePctg'],zt['offensiveZoneEvPctg'])
jm=pd.read_parquet(R/'lab/xg_v2/jm_2022.parquet').groupby('pid')[['toi','toi_pp','toi_sh']].sum(); s=seg(2022); q=pd.DataFrame(dict(pid=s['PP'].ravel(),o=np.repeat(s['Y'][:,1],5),t=np.repeat(s['Y'][:,0],5))).groupby('pid').sum(); q=q.join(jm).join(pd.DataFrame(E,index=['eo','ev']).T,how='inner'); q=q[(q.toi_pp>9000)&(q.toi_sh<900)]; q['e']=(q.eo*q.toi-q.ev*(q.toi-q.toi_pp))/q.toi_pp; print('EDGE avantage 2022 n',len(q),'corr %.2f'%q.e.corr(q.o/q.t),'moyennes',round(q.e.mean(),3),round((q.o/q.t).mean(),3))
M=mesures(range(2010,2027)); print(len(M),{k:(v.index.get_level_values(1).min(),v.index.get_level_values(1).max(),int(v.isna().sum())) for k,v in M.items() if k in('dn_net_tir','dn_xg','an_mult')})
sd=pd.concat([brut(y) for y in(2018,2019)]).groupby('pid')[['dn_sec','an_sec']].sum()
for k,c,m in(('dn_net_tir','dn_sec',10800),('dn_degage','dn_sec',10800),('an_propre','an_sec',14400)):
    v=M[k].xs(2019,level=1).dropna(); v=v[(sd[c].reindex(v.index)>m)&v.index.isin(D.pid[D.season==2019])].sort_values(); fm=lambda x:[(nom.get(i,i),'D' if isd[i] else 'A',round(a*3600,1)) for i,a in x.items()]; print(k,len(v),'haut',fm(v[::-1][:5]),'bas',fm(v[:5]))
