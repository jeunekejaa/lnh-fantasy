import pandas as pd, numpy as np, sys
from scipy.stats import poisson
from sklearn.linear_model import PoissonRegressor, LogisticRegression
L='/home/claude/lab/'; MODE=sys.argv[1] if len(sys.argv)>1 else 'dev'
d=pd.read_pickle(L+'gm_pred.pkl'); f=pd.read_pickle(L+'lu_feat.pkl'); sc=pd.read_pickle(L+'scores.pkl')
v2=pd.read_pickle(L+'gk11_pred.pkl')[['gameId','P21']]   # V2.1 memes matchs
fh=f.add_prefix('h_').rename(columns={'h_gameId':'gameId','h_team':'home'}); fa=f.add_prefix('v_').rename(columns={'v_gameId':'gameId','v_team':'away'})
d=d.merge(fh,on=['gameId','home']).merge(fa,on=['gameId','away']).merge(sc[['rh','ra','fin']],left_on='gameId',right_index=True)
d=d.merge(v2,on='gameId',how='left')
def side(x,home):
    s,o=('h','a') if home else ('a','h'); vs,vo=('h','v') if home else ('v','h')
    return pd.DataFrame({'lx':np.log(x[s+'x']),'lg':np.log(x[s+'g']),'lxa':np.log(x[o+'xa']),'lga':np.log(x[o+'ga']),
        'ogs':x[o+'gs'],'cre':x[vs+'_e_cre'],'ocre':x[vo+'_e_cre'],'odfa':x[vo+'_e_dfa'],'home':int(home),
        'b2b':x['b2b_h' if home else 'b2b_a'],'ob2b':x['b2b_a' if home else 'b2b_h']},index=x.index)
F=['lx','lg','lxa','lga','ogs','cre','ocre','odfa','home','b2b','ob2b']
N=11; I=np.arange(N)
def joint(lh,la,th,q,q2=0):
    P=poisson.pmf(I[:,None],lh)*poisson.pmf(I[None,:],la); P[N-1,:]+=0; 
    P=P*(1+th*np.eye(N)); P/=P.sum()
    if q>0:
        Q=P.copy()
        for i in range(N-1):
            for j in range(N-1):
                if i-j==1: Q[i,j]-=q*P[i,j]; Q[i+1,j]+=q*P[i,j]
                if j-i==1: Q[i,j]-=q*P[i,j]; Q[i,j+1]+=q*P[i,j]
        P=Q
    if q2>0:
        Q=P.copy()
        for i in range(N-1):
            for j in range(N-1):
                if i-j==2: Q[i,j]-=q2*P[i,j]; Q[i+1,j]+=q2*P[i,j]
                if j-i==2: Q[i,j]-=q2*P[i,j]; Q[i,j+1]+=q2*P[i,j]
        P=Q
    return P
def fit_params(lh,la,yh,ya,q2s=(0,)):
    best=None
    for th in [0,0.2,0.3,0.4,0.5,0.6,0.7,0.8,1.0,1.3]:
        for q in ([0,0.05,0.1,0.15,0.2,0.3] if len(q2s)==1 else [0.1,0.2,0.3,0.4,0.5]):
          for q2 in q2s:
            ll=0
            for a,b_,i,j in zip(lh[::3],la[::3],yh[::3],ya[::3]):
                ll+=np.log(joint(a,b_,th,q,q2)[min(i,N-1),min(j,N-1)]+1e-12)
            if best is None or ll>best[0]: best=(ll,th,q,q2)
    return best[1],best[2],best[3]
tests=range(2016,2020) if MODE=='dev' else range(2020,2027)
out=[]
for s in tests:
    tr=d[(d.season<s)&(d.season>=2015)]; te=d[d.season==s]
    Xtr=pd.concat([side(tr,1),side(tr,0)]); ytr=np.r_[tr.rh.values,tr.ra.values]
    pm=PoissonRegressor(alpha=1e-4,max_iter=1000).fit(Xtr[F],ytr)
    lh_tr=pm.predict(side(tr,1)[F]); la_tr=pm.predict(side(tr,0)[F])
    th,q,_=fit_params(lh_tr,la_tr,tr.rh.values,tr.ra.values)
    thD,qD,q2D=fit_params(lh_tr,la_tr,tr.rh.values,tr.ra.values,(0.1,0.2,0.3,0.4,0.5))
    tie=tr.rh==tr.ra; ot=LogisticRegression().fit(np.log(lh_tr/la_tr)[tie].reshape(-1,1),tr.win[tie])
    lh=pm.predict(side(te,1)[F]); la=pm.predict(side(te,0)[F])
    pot=ot.predict_proba(np.log(lh/la).reshape(-1,1))[:,1]; potc=float(tr.win[tie].mean())
    for k,(r,a,b_,po0) in enumerate(zip(te.itertuples(),lh,la,pot)):
        po=po0
        rec=dict(potc=potc,gameId=r.gameId,season=s,date=r.date,rh=r.rh,ra=r.ra,fin=r.fin,win=r.win,P21=r.P21,p_mkt=r.p_mkt,lh=a,la=b_,pot=po,th=th,q=q)
        for nm,(t_,q_,q2_) in {'A':(0,0,0),'B':(th,0,0),'C':(th,q,0),'D':(thD,qD,q2D)}.items():
            po=potc if nm=='D' else po0
            P=joint(a,b_,t_,q_,q2_); hw=np.tril(P,-1).sum(); tieP=np.trace(P)
            rec[nm+'_ll']=-np.log(P[min(r.rh,N-1),min(r.ra,N-1)]+1e-12); rec[nm+'_hw']=hw; rec[nm+'_tie']=tieP
            rec[nm+'_win']=hw+tieP*po
            tot=np.add.outer(I,I); rec[nm+'_o55']=P[tot>=6].sum(); rec[nm+'_o65']=P[tot>=7].sum()
            rec[nm+'_pts']=2*rec[nm+'_win']+tieP*(1-po)  # points attendus domicile
            if nm=='D':
                for sc_ in ['0-0','1-0','0-1','1-1','2-1','1-2','2-2','3-2','2-3','3-3','4-1','1-4','3-1','1-3','4-2','2-4','5-2']:
                    i,j=map(int,sc_.split('-')); rec['s'+sc_]=P[i,j]
        out.append(rec)
    print(s,'C theta',th,'q',q,'| D theta',thD,'q1',qD,'q2',q2D,'| OT domicile',round(potc,3),flush=True)
o=pd.DataFrame(out); o.to_pickle(L+f'sc_{MODE}.pkl')
