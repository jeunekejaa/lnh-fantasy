"""Reglage de 6 multiplicateurs sur 2021-22 SEULEMENT, puis validation figee 2022-23 a 2024-25."""
from valide import *
NOM=['sortie_neutre','sortie_zone','perte_offensive','perte_defensive','evt_neutre','evt_tir']
def deforme(Q,B,th):
    m=np.exp(th); Q=Q.copy(); B=B.copy()
    for i in range(6):
        for j in range(6):
            if i==j: continue
            f=1
            if Z[i]==0 and Z[j]!=0: f*=m[0]
            if Z[i]!=0 and Z[j]!=Z[i]: f*=m[1]
            if P[i]!=P[j] and Z[i]*P[i]>0: f*=m[2]
            if P[i]!=P[j] and Z[i]*P[i]<0: f*=m[3]
            Q[:,i,j]*=f
        s=Q[:,i].sum(1)-Q[:,i,i]; k=np.minimum(1,.9/s); Q[:,i]*=k[:,None]; Q[:,i,i]=1-s*k
    B[2:4,:24]*=m[4]; B[:,:6]*=m[5]; return Q,B
def score(a):
    s=0
    for m in(a.pos!='D',a.pos=='D'):
        for x,y,w in(('oev','eoev',1),('na','en',.15),('da','ed',.15),('oa','eo',.15)): s+=w*np.corrcoef(a[x][m],a[y][m])[0,1]/2
    return s-2*abs(a.na.mean()-a.en.mean())
if __name__=='__main__':
    z=np.load(O/'par0.npz'); Q0,B0=z['Q'],z['B']; f=O/'theta.npy'
    if sys.argv[1]=='regle':
        d=charge(2021); E=edge(2021); th=np.load(f) if f.exists() else np.zeros(6); ev=lambda t:score(table(d,fb(d,*deforme(Q0,B0,t))[0],E)); b=ev(th); print('depart',round(b,4)); pas=float(sys.argv[2]); n=0
        while time.time()-t0<float(sys.argv[3]) and pas>.04:
            mieux=False
            for i in range(6):
                for sg in(1,-1):
                    t=th.copy(); t[i]+=sg*pas; s=ev(t); n+=1
                    if s>b+1e-4: th,b,mieux=t,s,True; break
            print(n,round(b,4),dict(zip(NOM,np.round(np.exp(th),2))),pas,flush=True); np.save(f,th)
            if not mieux: pas/=2
        dit(table(d,fb(d,*deforme(Q0,B0,th))[0],E),'2021 (reglage)')
    else:
        th=np.load(f); T_=[]
        for y in(2022,2023,2024):
            d=charge(y); E=edge(y); a=table(d,fb(d,*deforme(Q0,B0,th))[0],E); a0=table(d,fb(d,Q0,B0)[0],E); a['oev0']=a0.oev; dit(a,str(y)); print('   sans reglage',[round(np.corrcoef(a.oev0[m],a.eoev[m])[0,1],3) for m in(a.pos!='D',a.pos=='D')]); T_.append(a)
        a=pd.concat(T_).reset_index(); a.to_parquet(O/'validation.parquet'); rng=np.random.default_rng(1)
        for n,m in(('att',a.pos!='D'),('def',a.pos=='D')):
            q=a[m].copy(); c=['oev','cf','zs','eoev']; q[c]=q[c]-q.groupby('season')[c].transform('mean'); W=np.c_[q.cf,q.zs]; W3=np.c_[W,q.oev]; ids=q.pid.unique(); gr={i:g.values for i,g in pd.Series(np.arange(len(q))).groupby(q.pid.values)}
            r=[]
            for b in range(401):
                i=np.arange(len(q)) if b==0 else np.concatenate([gr[k] for k in rng.choice(ids,len(ids))]); v=q.eoev.values[i]; c1=np.corrcoef(q.oev.values[i],v)[0,1]; c2=np.corrcoef(q.cf.values[i],v)[0,1]; R2=lambda w:np.corrcoef(w[i]@np.linalg.lstsq(w[i],v,rcond=None)[0],v)[0,1]; r.append((c1,c2,c1-c2,R2(W),R2(W3)))
            r=np.array(r); print('TOUT 2022-24',n,len(q),'HMM %.3f tirs %.3f ecart %+.3f'%tuple(r[0,:3]),'[%.3f;%.3f]'%tuple(np.percentile(r[1:,2],[2.5,97.5])),'tirs+mises %.3f ; +HMM %.3f'%tuple(r[0,3:]))
