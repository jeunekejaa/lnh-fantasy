"""LE VOTE DES ENTRAINEURS. mesures() -> dict nom -> Series (pid, season), 2010-2026. Aucune stat de production.
Etape 1 extrait(y) : par match-joueur, secondes (ou mises au jeu) dans chaque situation a enjeu ; plus les confrontations aux mises au jeu 5c5.
Etape 2 cote() : choix parmi les coequipiers de meme position habilles ce soir-la. part attendue = theta_i / somme theta (Bradley-Terry/Luce),
fenetre 3 saisons (1, .5, .25), prudence k ; les changements d'equipe relient la ligue."""
import numpy as np, pandas as pd, pathlib
R=pathlib.Path(__file__).resolve().parents[2]; L=R/'lab/revolution_v1'; O=L/'vote'; O.mkdir(exist_ok=True); TM=3900
SIT=['ev','lead','trail','pk','pp','ot','dz','oz','apga','apgf']  # apga : mise au jeu suivant un but accorde
UNIT=dict(ev=45,lead=45,trail=45,pk=45,pp=45,ot=45,dz=1,oz=1,apga=1,apgf=1)
def extrait(y,force=False):
    f1,f2=O/f'part_{y}.parquet',O/f'duel_{y}.parquet'
    if f1.exists() and f2.exists() and not force: return pd.read_parquet(f1),pd.read_parquet(f2)
    e=pd.read_parquet(L/f'ev_{y}.parquet',columns=['game','per','t','typ','own','H','A','zone']); p=pd.read_parquet(L/f'pr_{y}.parquet')
    jm=pd.read_parquet(R/f'lab/xg_v2/jm_{y}.parquet',columns=['game','pid','team','pos'])
    gm=e.groupby('game')[['H','A']].first(); gi=pd.Series(np.arange(len(gm)),gm.index); n=len(gm)*TM
    p=p[p.game.isin(gm.index)&(p.b>p.a)]; p=p.assign(gi=gi.reindex(p.game).values); p=p[p.a<TM]; p['home']=p.team.values==gm.H.values[p.gi]
    p['A0']=p.gi*TM+p.a; p['B0']=p.gi*TM+p.b.clip(upper=TM); p=p.sort_values('A0')
    def nb(q): return np.cumsum(np.bincount(q.A0,minlength=n+1)[:n]-np.bincount(q.B0,minlength=n+1)[:n]).astype(np.int8)
    sk={h:nb(p[~p.G&(p.home==h)]) for h in(True,False)}; go={h:nb(p[p.G&(p.home==h)]) for h in(True,False)}
    e=e[(e.t<TM)&e.game.isin(gm.index)]; e=e.assign(T=gi.reindex(e.game).values*TM+e.t)
    G=e[(e.typ=='goal')&(e.per<=4)]; gh=(G.own==G.H).values
    s=np.bincount(G['T'][gh],minlength=n).astype(np.int32)-np.bincount(G['T'][~gh],minlength=n).astype(np.int32); diff=np.cumsum(s.reshape(-1,TM),1).ravel(); del s
    t=np.tile(np.arange(TM),len(gm)); five=(sk[True]==5)&(sk[False]==5)&(go[True]==1)&(go[False]==1); late=(t>=3000)&(t<3600)
    fo=e[(e.typ=='faceoff')]; fo=fo[five[fo['T']]]
    ev2=e[e.typ.isin(['goal','faceoff'])].copy(); ev2['pt']=ev2.typ.shift(); ev2['po']=ev2.own.shift(); ev2['pg']=ev2.game.shift()
    pq=ev2[(ev2.typ=='faceoff')&(ev2.pt=='goal')&(ev2.pg==ev2.game)]; pq=pq[five[pq['T']]]
    P=[]; pt=lambda T:np.bincount(T,minlength=n)
    for h in(True,False):
        d=diff if h else -diff; m,o=sk[h],sk[not h]; own=(fo.H if h else fo.A); z=np.where(fo.own==own,fo.zone,fo.zone.map({'O':'D','D':'O','N':'N'})); us=(pq.po==(pq.H if h else pq.A)).values
        I=dict(ev=five,lead=late&(d==1)&(m==5)&(o>=5),trail=late&(d==-1)&(m>=5)&(o==5),pk=(m<o)&(o<=5)&(go[not h]==1)&(t<3600),
               pp=(m>o)&(m<=5)&(go[h]==1)&(t<3600),ot=(t>=3600)&(m>=3)&(m==o),
               dz=pt(fo['T'].values[z=='D']),oz=pt(fo['T'].values[z=='O']),apga=pt(pq['T'].values[~us]),apgf=pt(pq['T'].values[us]))
        q=p[~p.G&(p.home==h)]; r=q[['game','team','pid','home']].copy()
        for k in SIT: c=np.concatenate([[0],np.cumsum(I[k],dtype=np.int32)]); r[k]=c[q.B0]-c[q.A0]
        P.append(r.groupby(['game','team','pid','home'],as_index=False)[SIT].sum())
    P=pd.concat(P).merge(jm.assign(isD=(jm.pos=='D').astype(int))[['game','pid','isD']],on=['game','pid']); P['season']=y
    # duels : qui est sur la glace a chaque mise au jeu 5c5
    fo=fo.sort_values('T').drop_duplicates('T'); FT=fo['T'].values; q=p[~p.G]; a=np.searchsorted(FT,q.A0); b=np.searchsorted(FT,q.B0); k=b-a
    ix=np.repeat(a,k)+np.arange(k.sum())-np.repeat(np.cumsum(k)-k,k)
    U=pd.DataFrame(dict(fo=ix.astype(np.int32),game=np.repeat(q.game.values,k),pid=np.repeat(q.pid.values,k),home=np.repeat(q.home.values,k)))
    zz=np.where(fo.own==fo.H,fo.zone,fo.zone.map({'O':'D','D':'O','N':'N'})); U['zh']=pd.Series(zz).map({'O':1,'N':0,'D':-1}).fillna(0).astype(np.int8).values[U.fo]
    U['arret']=(fo.t.values%1200>0)[U.fo]
    P.to_parquet(f1); U.to_parquet(f2); return P,U
_C={}
def part(y):
    if y not in _C: _C[y]=extrait(y)[0]
    return _C[y]
def cote(y,sits,k=3.,fen=3,it=400):
    """log-cote reliee entre equipes, connue a la fin de la saison y."""
    q=pd.concat([part(s).assign(w0=.5**(y-s)) for s in range(max(2010,y-fen+1),y+1)]); w=sum(q[s].values/UNIT[s] for s in sits)*q.w0.values
    i,ids=pd.factorize(q.pid); g=q.groupby(['game','team','isD']).ngroup().values; N=np.bincount(g,w); W=np.bincount(i,w)
    E0=np.bincount(i,(N/np.bincount(g))[g]); th=(W+k)/(E0+k)
    for _ in range(it): th=(W+k)/(np.bincount(i,(N/np.bincount(g,th[i]))[g])+k)
    return pd.Series(np.log(th),index=pd.MultiIndex.from_arrays([np.asarray(ids),np.full(len(ids),y)],names=['pid','season']))
FAM=dict(calme=['ev'],protege=['lead','dz','pk'],pousse=['trail','oz','pp','ot'],apres_but=['apga'],lead=['lead'],trail=['trail'],pk=['pk'],pp=['pp'],ot=['ot'],dz=['dz'],oz=['oz'],
         enjeu=['lead','trail','pk','ot','dz','apga'])
def cotes(ys=range(2010,2027)):
    """toutes les cotes reliees + temoins brut_* (memes donnees, NON reliees : it=0)."""
    f=O/'cotes.parquet'; old=pd.read_parquet(f) if f.exists() else None; todo=[y for y in ys if old is None or y not in set(old.index.get_level_values(1))]
    out=[] if old is None else [old]
    for y in todo:
        out.append(pd.DataFrame({n:cote(y,s) for n,s in FAM.items()}|{'brut_'+n:cote(y,FAM[n],it=0) for n in('calme','enjeu')})); _C.pop(y-2,None)
    r=pd.concat(out).sort_index()
    if todo: r.to_parquet(f)
    return r

# ---------- (b) vote de l'ADVERSAIRE ----------
def _ridge(U,y,lam,it=60):
    """effet de chaque joueur sur la qualite adverse envoyee, coequipiers separes : moindres carres prudents (gradient conjugue)."""
    i,ids=pd.factorize(U.pid); f,fu=pd.factorize(U.fo); yy=y.reindex(fu).values
    M=lambda b:np.bincount(i,np.bincount(f,b[i])[f],minlength=len(ids))+lam*b
    b=np.zeros(len(ids)); r=np.bincount(i,yy[f]); p=r.copy(); rs=r@r
    for _ in range(it):
        q=M(p); a=rs/(p@q); b+=a*p; r-=a*q; n=r@r; p=r+n/rs*p; rs=n
        if n<1e-10: break
    return pd.Series(b,ids)
def duel(y):
    """par joueur-saison : somme (S) et nombre (N) de la qualite adverse, selon que l'adversaire a (1) ou n'a pas (0) le dernier changement ; + ridge."""
    f=O/f'resp_{y}.parquet'
    if f.exists(): return pd.read_parquet(f)
    P,U=extrait(y); c=cotes(range(2010,2027)); c=c.xs(y,level='season'); pos=P.groupby('pid').isD.max(); U=U[U.pid.isin(pos.index)]; U['isD']=pos.reindex(U.pid).values
    out={}
    for nm,col in(('calme','calme'),('prot','protege'),('pous','pousse')):
        U['q']=c[col].reindex(U.pid).values
        for d,dn in((0,'F'),(1,'D')):
            v=U[U.isD==d]; a=v.groupby(['fo','home'],as_index=False).agg(q=('q','mean'),game=('game','first'),zh=('zh','first'))
            a['q']-=a.groupby(['game','home']).q.transform('mean')   # par rapport a la moyenne de ce club ce soir-la
            a['q']-=a.groupby(['home','zh']).q.transform('mean')     # zone de la mise au jeu retiree
            a=a.set_index(['fo','home']).q
            for last in(1,0):                                        # last=1 : l'adversaire est local
                w=U[U.home==(last==0)]; qa=a.xs(last==1,level='home'); w=w[w.fo.isin(qa.index)]; qq=qa.reindex(w.fo).values
                g=pd.Series(qq,w.index).groupby(w.pid.values); out[f'S_{nm}_{dn}{last}']=g.sum(); out[f'N_{nm}_{dn}{last}']=g.size()
                if nm!='pous': out[f'R_{nm}_{dn}{last}']=_ridge(w,qa,150.)
                h=(w.game%2==0).values
                if nm=='calme': g=pd.Series(qq[h],w.index[h]).groupby(w.pid.values[h]); out[f'S2_{dn}{last}']=g.sum(); out[f'N2_{dn}{last}']=g.size()
    r=pd.DataFrame(out); r.index.name='pid'; r['season']=y; r=r.reset_index().set_index(['pid','season']); r.to_parquet(f); return r
def _cum(s,n,k):
    """3 saisons (1, .5, .25), ramene vers 0 avec k mises au jeu de prudence."""
    d=pd.DataFrame(dict(s=s,n=n)).fillna(0).reset_index(); idx=pd.MultiIndex.from_frame(d[['pid','season']])
    z=sum((d.assign(season=d.season+j).set_index(['pid','season'])[['s','n']]*.5**j).reindex(idx).fillna(0) for j in(0,1,2)); return z.s/(z.n+k)
def mesures(ys=range(2010,2027)):
    c=cotes(ys); r=pd.concat([duel(y) for y in ys]); m={'vote_'+k:c[k] for k in FAM}
    m['vote_ecart_enjeu']=c.enjeu-c.calme; m['vote_ecart_protege']=c.protege-c.calme; m['vote_protege_moins_pousse']=c.protege-c.pousse
    m['temoin_brut_calme']=c.brut_calme; m['temoin_brut_enjeu']=c.brut_enjeu; m['lien_calme']=c.calme-c.brut_calme
    for nm in('calme','prot','pous'):
        q={dn+str(l):_cum(r[f'S_{nm}_{dn}{l}'],r[f'N_{nm}_{dn}{l}'],200) for dn in'FD' for l in(0,1)}
        m['respect_'+nm]=(q['F1']-q['F0'])+(q['D1']-q['D0']); m['respect_'+nm+'_D']=q['D1']-q['D0']
        if nm!='pous': m['respect_'+nm+'_isole']=sum(r[f'R_{nm}_{dn}1']-r[f'R_{nm}_{dn}0'] for dn in'FD')
    m['adversite_calme']=sum(_cum(r[f'S_calme_{dn}1'],r[f'N_calme_{dn}1'],200) for dn in'FD')
    return m

