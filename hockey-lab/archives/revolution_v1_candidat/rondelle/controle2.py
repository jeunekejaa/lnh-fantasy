"""Controles : signe de la cible, temoin (meme ridge sur les TIRS bruts, sans reconstruction), decomposition, noms 2019."""
import sys,pathlib; H=pathlib.Path(__file__).resolve().parent; sys.path[:0]=[str(H),str(H.parent)]
import banc,mesure; from mesure import *
D=banc.D; T=banc.T; key=banc.key
yd=T['defense'][0]; print('signe defense : corr cible avec contre_tir',round(np.corrcoef(yd.fillna(yd.mean()),banc.XT['contre_tir'].fillna(0))[0,1],3),'avec n_xa/n_sd',round(yd.corr(D.n_xa/D.n_sd),3))
def tirs(y):
    f=O/f'tirs_{y}.npz'
    if f.exists(): return np.load(f)
    d=charge(y); G=len(d['gs']); K=TM+1; k=~d['G']; c5=d['c5']; cut=np.zeros((K,G),bool); cut[d['a'],d['pi']]=True; cut[d['b'],d['pi']]=True; cut[0]=True; cut[:-1]|=d['fo']; cut[1:TM]|=c5[1:]!=c5[:-1]
    lab=(cut.T.ravel().cumsum()-1).reshape(G,K).T; n=lab.max()+1; sec=np.bincount(lab[:TM][c5],minlength=n); m=(d['S']<6)&c5[d['s'],d['g']]; q=lab[d['s'][m],d['g'][m]]; h=d['S'][m]%2
    c=np.stack([np.bincount(q[h==1],minlength=n),np.bincount(q[h==0],minlength=n)],1)[sec>0]; assert len(c)==len(np.load(O/f'st_{y}.npz')['Y']); np.savez_compressed(f,c=c.astype(np.int8)); return np.load(f)
def iso_tirs(y,lam):
    D_=[(np.load(O/f'st_{y-i}.npz'),tirs(y-i)['c'].astype(float),.5**i) for i in(0,1,2) if y-i>=2010]; ids=np.unique(np.concatenate([z['pid'] for z,_,_ in D_])); n=len(ids); A=np.zeros((2*n+3,)*2); b=np.zeros(2*n+3)
    for z,c_,p in D_:
        r=z['r']; c=np.searchsorted(ids,z['pid']); h=z['h']; mz=z['mz'].astype(float); N=len(c_); w=z['Y'][:,5].astype(float)
        for dl,e,zz in((True,c_[:,1],-mz),(False,c_[:,0],mz)):
            V=sp.hstack([sp.csr_matrix((np.ones(len(r)),(r,np.where(h==dl,c,c+n))),(N,2*n)),sp.csr_matrix(np.c_[zz>0,zz!=0,np.ones(N)].astype(float))]).tocsr(); A+=p*(V.T@V.multiply(w[:,None]).tocsr()).toarray(); b+=p*(V.T@e)
    s=np.linalg.solve(A+np.diag(np.r_[np.full(2*n,lam),np.full(3,1e-3)]),b); return pd.DataFrame(dict(t_def=-s[:n],t_off=s[n:2*n]),index=pd.MultiIndex.from_arrays([ids,np.full(n,y)],names=['pid','season']))
W=pd.concat([iso_tirs(y,15000.) for y in range(2012,2020)]); M=mesures(); M={k:v[v.index.get_level_values(1)<=2019] for k,v in M.items()}
J=pd.concat([W,M['iso_sortie']],axis=1).dropna(); print('corr iso_sortie / temoins',J.corr().iloc[-1].round(2).to_dict())
print('## temoin : ridge tirs contre/pour'); banc.juge({'t_def':W.t_def,'t_off':W.t_off},cas=('defense','net'))
XT0=banc.XT
banc.XT=pd.concat([XT0]+[banc._col(W[c]).rename(c) for c in W],axis=1); print('## iso_sortie PAR-DESSUS le temoin'); banc.juge({'iso_sortie':M['iso_sortie']},cas=('defense','net','attaque')); banc.XT=XT0
# decomposition : une saison brute, relative, sans chevauchement
q=pd.concat([pd.read_parquet(O/f'jb_{y}.parquet') for y in range(2012,2020)]); r=pd.DataFrame(dict(pid=q.pid,season=q.season,sec=q.sec,D=q.D,O=q.O,tD=q.D-q.sec*q.h_D/q.h_sec,xD=q.xa-q.D*q.h_xa/q.h_D,tO=q.O-q.sec*q.h_O/q.h_sec,xO=q.xf-q.O*q.h_xf/q.h_O)).groupby(['pid','season']).sum(); r=r[r.sec>36000]
v=pd.DataFrame({'temps zone def':r.tD/r.sec,'danger par sec de zone def':r.xD/r.D,'temps zone off':r.tO/r.sec,'danger par sec de zone off':r.xO/r.O}).reset_index(); v['def']=pos().reindex(v.pid).values.astype(bool)
c=list(v.columns[2:6]); v[c]=v[c]-v.groupby(['season','def'])[c].transform('mean'); m=v.merge(v.assign(season=v.season-1),on=['pid','season'],suffixes=('','_n')); rng=np.random.default_rng(3); gr=[g.values for _,g in pd.Series(np.arange(len(m))).groupby(m.pid.values)]
for dd in(False,True):
    for k in c:
        x=m[[k,k+'_n']].values; dv=m['def'].values==dd; gg=[g for g in gr if dv[g[0]]]; b=[np.corrcoef(x[np.concatenate([gg[i] for i in rng.integers(0,len(gg),len(gg))])].T)[0,1] for _ in range(300)]; print('defenseurs' if dd else 'attaquants',k,'repetition %.2f'%np.corrcoef(x[dv].T)[0,1],np.round(np.percentile(b,[2.5,97.5]),2),'paires',dv.sum())
import json,glob
nom={}
for f in glob.glob(str(R/'donnees/edge/*.json')):
    p=json.load(open(f,encoding='utf-8'))['player']; nom[p['id']]=p['firstName']['default']+' '+p['lastName']['default']
z=D[(D.season==2019)&(D.toi_ev>42000 if D.toi_ev.median()>5000 else D.toi_ev>700)][['pid','isD','toi_ev']].copy(); z['v']=M['iso_sortie'].xs(2019,level=1).reindex(z.pid).values; z['n']=z.pid.map(nom).fillna(z.pid.astype(str)); z=z.dropna().sort_values('v')
print(len(z)); print('haut',[(a,'D' if d else 'A',round(1e4*b,1)) for a,d,b in z[['n','isD','v']].iloc[::-1].head(8).values]); print('bas',[(a,'D' if d else 'A',round(1e4*b,1)) for a,d,b in z[['n','isD','v']].head(8).values])
