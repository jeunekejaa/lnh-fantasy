"""mesures() : dict nom -> Series (pid, season), connue a la fin de `season`. Ne juge rien. Lancer tirs.py d'abord (table des tirs).
kalman(comp) = modele hierarchique de carriere : chaque joueur a un talent cache (vecteur) qui derive d'une saison a l'autre (memoire RHO par an) ; on n'observe que des taux bruites.
Covariances du talent = covariances ENTRE saisons differentes du meme joueur (la chance n'y entre pas), estimees sur les saisons <= max(s, 2015)."""
import pathlib,numpy as np,pandas as pd
R0=pathlib.Path(__file__).resolve().parents[2]; TT=R0/'lab/revolution_v1/finition/tirs.parquet'; RHO=.9; _c={}
def tirs():
    if 'X' not in _c:
        X=pd.read_parquet(TT).rename(columns={'shooter':'pid'}); X=X[X.pid>0]; pr=X.dist<=30; vi=X.dt0<=4; b=X.but
        X['pres']=b.where(pr); X['loin']=b.where(~pr); an=X.sk_for>X.sk_ag; X['an']=b.where(an); X['eg']=b.where(~an)
        X['pv']=b.where(pr&vi); X['pl']=b.where(pr&~vi); X['lv']=b.where(~pr&vi); X['ll']=b.where(~pr&~vi)
        po=X.tyc.map(dict(enumerate(range(12)))); t=X.type; X['poignet']=b.where(t.isin(['wrist','snap'])); X['frappe']=b.where(t=='slap'); X['devie']=b.where(t.isin(['tip-in','deflected'])); X['revers']=b.where(~t.isin(['wrist','snap','slap','tip-in','deflected']))
        _c['X']=X; _c['d']=(X.groupby('pid').isD.mean()>.5).astype(int)
    return _c['X'],_c['d']
def kalman(comp,cible=None,rho=RHO,s_min=2013,s_max=2026,prior=None):
    """cible : None = premiere composante ; sinon liste de composantes disjointes, melangees selon la part de tirs du joueur (3 saisons)"""
    X,isd=tirs(); K=len(comp); g=X.groupby(['pid','season'])[comp]; S=g.sum(); N=g.count(); out={}
    E=X[comp].values.astype(float); do=~np.isnan(E); E0=np.where(do,E,0.); Dm=do.astype('float32'); nab={}
    for a in range(K):
        for b in range(a,K): nab[a,b]=pd.Series(Dm[:,a]*Dm[:,b]).groupby([X.pid.values,X.season.values]).sum().reindex(S.index).values
    if prior is not None: S[comp[0]]=S[comp[0]]-N[comp[0]]*prior.reindex(S.index).fillna(0)
    p=S.index.get_level_values(0).values; se=S.index.get_level_values(1).values; dv=isd.reindex(p).values; Sv=S.values.astype(float); Nv=N.values.astype(float); xs=X.season.values; xd=isd.reindex(X.pid).values
    pos={k:i for i,k in enumerate(zip(p,se))}
    for d in(0,1):
        for s in range(s_min,s_max+1):
            sm=max(s,2015); m=(dv==d)&(se<=sm); 
            if not ((dv==d)&(se==s)).any(): continue
            if (d,sm,'mu') not in out:
                mu=np.stack([Sv[(dv==d)&(se==q)].sum(0)/np.maximum(Nv[(dv==d)&(se==q)].sum(0),1) for q in range(2012,sm+1)]); z=(xd==d)&(xs<=sm); e=E0[z]; dd=Dm[z].astype(float); V=(e.T@e)/np.maximum(dd.T@dd,1)
                Y=np.where(Nv>0,Sv/np.maximum(Nv,1),0)-mu[np.minimum(se,sm)-2012]; num=np.zeros((K,K)); den=np.zeros((K,K))
                for h in(1,2,3):
                    i=np.array([i for i in np.flatnonzero(m) if (p[i],se[i]+h) in pos and se[i]+h<=sm],int); j=np.array([pos[p[k],se[k]+h] for k in i],int)
                    if len(i)==0: continue
                    W1=np.sqrt(Nv[i]); W2=np.sqrt(Nv[j]); num+=((Y[i]*W1).T@(Y[j]*W2))*rho**h; den+=(W1.T@W2)*rho**(2*h)
                C=num/np.maximum(den,1e-9); C=(C+C.T)/2; w,v=np.linalg.eigh(C/np.sqrt(np.outer(np.diag(V),np.diag(V)))); C=(v*np.maximum(w,1e-7))@v.T*np.sqrt(np.outer(np.diag(V),np.diag(V))); out[d,sm,'mu']=(mu,V,C,Y)
            mu,V,C,Y=out[d,sm,'mu']; act=np.unique(p[(dv==d)&(se<=s)&(se>=s-2)]); idx=np.flatnonzero((dv==d)&(se<=s)&(se>s-8)); by=pd.Series(idx).groupby(p[idx]).apply(np.array)
            for q in act:
                I=by[q]; T=len(I); G=rho**np.abs(se[I][:,None]-se[I][None]); A=np.kron(G,C); y=Y[I].ravel(); R=np.zeros((T*K,T*K))
                for t,i in enumerate(I):
                    n=np.maximum(Nv[i],1e-3); Nab=np.array([[nab[min(a,b),max(a,b)][i] for b in range(K)] for a in range(K)]); R[t*K:t*K+K,t*K:t*K+K]=V*Nab/np.outer(n,n)+np.diag(np.where(Nv[i]>0,0,1e3))
                if cible is None: c=np.eye(K)[0]
                else: r3=I[se[I]>=s-2]; c=np.zeros(K); h=Nv[r3].sum(0)+Nv[(dv==d)&(se==s)].sum(0)/Nv[(dv==d)&(se==s)].sum()*30; ii=[comp.index(a) for a in cible]; c[ii]=h[ii]/h[ii].sum()
                k=np.kron(rho**(s+1-se[I]),C@c); out[q,s]=100*k@np.linalg.solve(A+R,y)
    return pd.Series({k:v for k,v in out.items() if len(k)==2}).rename_axis(['pid','season'])
def recul(num,den,k,w=(1,.5,.25)):
    X,isd=tirs(); q=pd.DataFrame(dict(n=num,d=den)); t=sum((q.reset_index().assign(season=lambda z:z.season+i).set_index(['pid','season'])*v).reindex(q.index).fillna(0) for i,v in enumerate(w)); g=[isd.reindex(t.index.get_level_values(0)).values,t.index.get_level_values(1)]; m=t.n.groupby(g).transform('sum')/t.d.groupby(g).transform('sum'); return (t.n+k*m)/(t.d+k)
def profil():
    """ce que le role du joueur dit de son tir (aucun but dedans) : volume, glace d'avantage, qualite, distance, type, imprevisibilite, age"""
    X,isd=tirs(); J=pd.concat([pd.read_parquet(R0/f'lab/xg_v2/jm_{y}.parquet',columns=['pid','toi','toi_ev','toi_pp']).assign(season=y) for y in range(2012,2027) if (R0/f'lab/xg_v2/jm_{y}.parquet').exists()]); j=J.groupby(['pid','season']).agg(toi=('toi','sum'),ev=('toi_ev','sum'),pp=('toi_pp','sum'),gp=('toi','size')); g=X.groupby(['pid','season']); q=pd.DataFrame(dict(n=g.size())).join(j).fillna(0); q['toi']=q.toi.clip(lower=600)
    x=pd.DataFrame(index=q.index); x['vol']=np.log((q.n+5)/(q.toi/3600+1)); x['pp']=q.pp/q.toi; x['glace']=q.toi/q.gp.clip(lower=1); x['xg']=g.xg_cal.mean(); x['dist']=g.dist.mean()
    for t in('slap','snap','tip-in','backhand'): x[t]=(X.type==t).groupby([X.pid,X.season]).mean()
    x['imprev']=signatures()['imprev_tout'].reindex(x.index); import sys; sys.path.insert(0,str(R0/'revolution_v1')); from banc import D; nai=(D.season-D.age).groupby(D.pid).median(); a=pd.Series(x.index.get_level_values(1)-nai.reindex(x.index.get_level_values(0)).values,x.index).fillna(26); x['age']=a; x['age2']=(a-27)**2
    k=[isd.reindex(x.index.get_level_values(0)).values,x.index.get_level_values(1)]; return ((x-x.groupby(k).transform('mean'))/x.groupby(k).transform('std')).fillna(0).clip(-3,3),q.n
def a_priori(comp=('but',),cible=None,ridge=2000,s_max=2026,seul=False):
    X,isd=tirs(); x,n=profil(); g=X.groupby(['pid','season']); y=g.but.mean().reindex(x.index).values; se=x.index.get_level_values(1); dv=isd.reindex(x.index.get_level_values(0)).values; L=[]
    for s in range(2013,s_max+1):
        P=pd.Series(0.,x.index)
        for d in(0,1): m=(dv==d)&(se<=max(s,2015)); Z=x.values[m]; w=n.values[m]; yy=y[m]-np.average(y[m],weights=w); P[dv==d]=x.values[dv==d]@np.linalg.solve((Z*w[:,None]).T@Z+ridge*np.eye(Z.shape[1]),(Z*w[:,None]).T@yy)
        if seul: L.append(100*P[se==s]); continue
        k=kalman(list(comp),cible,s_min=s,s_max=s,prior=P); L.append(k+100*P.reindex(k.index).fillna(0))
    return pd.concat(L)
def signatures():
    X,_=tirs(); g=X.groupby(['pid','season']); o={}
    for c,k in(('cadre',300),('large',300),('haut',400),('poteau',800),('gel',400),('rebond',1500),('suite',1500)): o['sig_'+c]=recul(g['r_'+c].sum(),g['r_'+c].count(),k)
    # imprevisibilite : 1 - probabilite que deux de ses tirs soient pareils (sans biais de nombre)
    X=X.assign(ou=(X.dc.astype(int)*10+np.digitize(X.Y,[-20,-8,8,20])),ty2=X.type)
    for n,c in(('type',['ty2']),('lieu',['ou']),('tout',['ou','ty2'])):
        q=X.groupby(['pid','season']+c).size(); a=(q*(q-1)).groupby(level=[0,1]).sum(); t=q.groupby(level=[0,1]).sum(); o['imprev_'+n]=1-recul(a,t*(t-1),2000)
    return o
MODELES={'carriere_h':(['but'],None),'carriere_gardien':(['r_butg'],None),'pres_loin':(['pres','loin'],['pres','loin']),'rapide':(['pv','pl','lv','ll'],['pv','pl','lv','ll']),'type':(['poignet','frappe','devie','revers'],['poignet','frappe','devie','revers']),
 'ratage':(['but','r_poteau','r_haut','r_cadre'],None),'tout_flux':(['but','r_poteau','r_haut','r_cadre','r_gel','r_rebond','r_suite'],None),'situation':(['eg','an'],['eg','an'])}
def mesures(noms=None): 
    o={k:kalman(*v) for k,v in MODELES.items() if noms is None or k in noms}
    if noms is None: o.update(signatures()); o['role_seul']=a_priori(seul=True); o['role_carriere']=a_priori(); o['role_ratage']=a_priori(('but','r_poteau','r_haut','r_cadre'))
    return o
if __name__=='__main__': pd.DataFrame(mesures()).to_parquet(TT.parent/'mesures.parquet')
