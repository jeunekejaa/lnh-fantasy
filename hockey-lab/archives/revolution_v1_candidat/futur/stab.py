"""stabilite d'une saison a l'autre (2012-2019) selon la prudence, puis palmares des gestes 2016-2019"""
import sys,numpy as np,pandas as pd
from mesure import *
def wc(a,b,w):
    a=a-np.average(a,weights=w); b=b-np.average(b,weights=w); return (w*a*b).sum()/np.sqrt((w*a*a).sum()*(w*b*b).sum())
if sys.argv[1]=='stab':
    LS=(100,300,1000,3000); R={l:[] for l in LS}
    for y in range(2012,2020):
        for l,d in rapm(lire(y),LS).items(): R[l].append(d.assign(season=y))
    for l in LS:
        z=pd.concat(R[l]); z.index.name='pid'; z=z.reset_index(); m=z.merge(z.assign(season=z.season-1),on=['pid','season'],suffixes=('','_n')); m=m[(m.toi>300)&(m.toi_n>300)]; w=2/(1/m.toi+1/m.toi_n)
        print(l,'n',len(m),'| meme sortie:',{c:round(wc(m[c],m[c+'_n'],w),3) for c in [a+b for a in('o_','d_') for b in SORT]},'| -> xG suivant:',{c:round(wc(m[c],m[c[:2]+'xg_n'],w),3) for c in [a+b for a in('o_','d_') for b in SORT]},'| -> buts suivants:',{c:round(wc(m[c],m[c[:2]+'go_n'],w),3) for c in [a+b for a in('o_','d_') for b in SORT]},flush=True)
else:
    a=pd.concat([pd.read_parquet(O/f'act_{y}.parquet') for y in range(2016,2020)]); a=a[(a.sit=='1551')&a.s.ne(0)&a.beh.notna()].copy(); X=a.x*a.s; a['z']=np.where(X>25,'off',np.where(X<-25,'def','neu'))
    vb=(a.beh-a.bea)*a.s; a['mod']=(a.afh-a.afa)*a.s-vb; a['reel']=a.r*a.s-vb; b=a.typ=='goal'; a['brut']=a.r*a.s; a['avant']=vb
    a.loc[b,'reel']=1-vb[b]
    sh=a.typ.isin(['shot-on-goal','missed-shot','goal','blocked-shot']); rng=np.random.default_rng(1); gi,_=pd.factorize(a.game); G=gi.max()+1; W=rng.multinomial(G,np.ones(G)/G,300)
    def lig(nm,q):
        q=q.values; n=np.bincount(gi[q],minlength=G); s=np.bincount(gi[q],a.reel.values[q],minlength=G); e=(W@s)/(W@n)*100; v=a.loc[q]
        print(f"{nm:28s} n {q.sum():7d}  par 100 gestes : avant {v.avant.mean()*100:+.2f}  apres reel {v.brut.mean()*100:+.2f}  gain reel {v.reel.mean()*100:+.2f} [{np.percentile(e,2.5):+.2f};{np.percentile(e,97.5):+.2f}]  gain modele {v['mod'].mean()*100:+.2f}")
    for t in ['faceoff','hit','giveaway','takeaway','shot-on-goal','missed-shot','blocked-shot','penalty']:
        for z in (['def','neu','off']):
            q=(a.typ==t)&(a.z==z)
            if q.sum()>1500: lig(t+' '+z,q)
    lig('TOUT TIR y compris buts',sh)
    X=X.abs(); d=np.hypot(89-a.x*a.s,a.y); ns=sh&(a.typ!='blocked-shot')
    for lo,hi in((0,15),(15,30),(30,45),(45,65)): lig(f'tir non bloque {lo}-{hi} pi',ns&(d>=lo)&(d<hi))
