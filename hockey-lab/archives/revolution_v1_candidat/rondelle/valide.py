import sys,json,glob,time
from rondelle import *
t0=time.time()
def edge(y):
    r=[]
    for f in glob.glob(str(R/f'donnees/edge/*_{y}{y+1}.json')):
        j=json.load(open(f,encoding='utf-8')); z=j.get('zoneTimeDetails')
        if z and z.get('offensiveZonePctg') is not None: r.append(dict(pid=j['player']['id'],pos=j['player']['position'],eo=z['offensiveZonePctg'],eoev=z['offensiveZoneEvPctg'],en=z['neutralZonePctg'],ed=z['defensiveZonePctg']))
    return pd.DataFrame(r).set_index('pid')
def zones(d,post):
    A=np.stack([post[:,:,:2].sum(2),post[:,:,2:4].sum(2),post[:,:,4:].sum(2)],2); ho=d['ho']; o={}
    X=np.zeros((TM,len(d['gs']),8)); X[:,:,:3]=A; X[:,:,5]=1
    m=d['S']<6; np.add.at(X,(d['s'][m],d['g'][m],3+1-d['S'][m]%2),1)
    m=(d['S']//6==4); z=(d['S'][m]%6)//2-1; k=z!=0; np.add.at(X,(d['s'][m][k],d['g'][m][k],np.where(z[k]>0,6,7)),1)
    for nm,ms in(('ev',d['viv']&(d['st']==0)),('all',d['viv']),('c5',d['c5'])):
        v=joueurs(d,X,ms); v[~ho]=v[~ho][:,[2,1,0,4,3,5,7,6]]; o[nm]=pd.DataFrame(v,columns=['O','N','D','cf','ca','sec','fo_o','fo_d']).assign(pid=d['pid'])[~d['G']].groupby('pid').sum()
    return o
def table(d,post,E,mn=18000):
    o=zones(d,post); al=o['all'].join(E,how='inner'); ev=o['ev'].reindex(al.index); c5=o['c5'].reindex(al.index)
    a=pd.DataFrame(dict(pos=al.pos,eo=al.eo,eoev=al.eoev,en=al.en,ed=al.ed,oev=ev.O/ev.sec,cf=ev.cf/(ev.cf+ev.ca),cfa=al.cf/(al.cf+al.ca),zs=(ev.fo_o-ev.fo_d)/ev.sec,oa=al.O/al.sec,na=al.N/al.sec,da=al.D/al.sec,s5=c5.sec)); a['season']=d['y']; return a[a.s5>mn]
def dit(a,nom=''):
    g=a.pos=='D'
    c=lambda x,y,m:round(np.corrcoef(a[x][m],a[y][m])[0,1],3)
    for n,m in(('att',~g),('def',g)):
        W=np.c_[np.ones(m.sum()),a[['cf','zs']][m]]; r=np.corrcoef(W@np.linalg.lstsq(W,a.eoev[m],rcond=None)[0],a.eoev[m])[0,1]
        print(f"{nom} {n} n={m.sum()} | OZ-ev HMM {c('oev','eoev',m)} tirs {c('cf','eoev',m)} tirs+mises(ajuste ici) {r:.3f} | tous O {c('oa','eo',m)} (tirs {c('cfa','eo',m)}) N {c('na','en',m)} D {c('da','ed',m)} (tirs {c('cfa','ed',m)}) | moy O/N/D {a.oa[m].mean():.3f} {a.na[m].mean():.3f} {a.da[m].mean():.3f} vs {a.eo[m].mean():.3f} {a.en[m].mean():.3f} {a.ed[m].mean():.3f} ; sd oev {a.oev[m].std():.4f} vs {a.eoev[m].std():.4f}",flush=True)
if __name__=='__main__':
    d=charge(2021); print('charge',round(time.time()-t0),'min 5c5/match',round(d['c5'].sum()/len(d['gs'])/60,1),'symboles',len(d['S'])); E=edge(2021)
    Q,B=ajuste(d,6); print(round(time.time()-t0)); post,_,_=fb(d,Q,B); dit(table(d,post,E),'2021'); np.savez(O/'par0.npz',Q=Q,B=B); print(np.round(Q[0],3)); print(np.round(B[:3,:24]*1000,1)); print(np.round(B[:,24:30],2)); print(round(time.time()-t0))
