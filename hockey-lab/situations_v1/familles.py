"""Nouvelles familles : ajoutent-elles aux equations actuelles ? Memes regles que cases_v1/positif.py. familles.py dev|conf"""
import sys,pathlib,json; QUAND=sys.argv[1]; ICI=pathlib.Path(__file__).resolve().parent; R0=ICI.parent; sys.path.insert(0,str(R0/'cases_v1')); sys.argv=['x','dev']; import positif as P; from positif import *
O=R0/'donnees/nhl_stats'; rd=lambda n:pd.concat([pd.DataFrame(json.loads(f.read_text(encoding='utf-8'))).assign(season=int(f.stem[-4:])) for f in sorted(O.glob(n+'_*.json')) if len(f.read_text())>5]).rename(columns={'playerId':'pid'}).set_index(['pid','season'])
pp_=rd('skater_puckPossessions'); fo=rd('skater_faceoffwins'); rt=rd('skater_realtime'); S=pd.read_parquet(R0/'lab/situations_v1/joueurs.parquet').groupby(['pid','season','sit'])[['dur','xf','xa']].sum().unstack(fill_value=0); S.columns=[f'{a}_{b}' for a,b in S.columns]
B=pd.DataFrame(index=S.index); B['fdp']=S['dur_FD+']; B['fdm']=S['dur_FD-']; B['sh']=S['dur_4v5']; B['ev']=S['dur_5v5']; B['tot']=S.filter(like='dur_').sum(axis=1); B['q4']=S['dur_4v4']+S['dur_3v3']; B['xf4']=S['xf_4v4']+S['xf_3v3']; B['xa4']=S['xa_4v4']+S['xa_3v3']; B['fdpxa']=S['xa_FD+']
B['ozd']=pp_.defensiveZoneStartPct.reindex(B.index)*B.ev; B['ozo']=pp_.offensiveZoneStartPct.reindex(B.index)*B.ev; B['fw']=fo.totalFaceoffWins.reindex(B.index); B['ft']=fo.totalFaceoffs.reindex(B.index); B['fdz']=fo.defensiveZoneFaceoffs.reindex(B.index); B['foz']=fo.offensiveZoneFaceoffs.reindex(B.index); B['hit']=rt.hits.reindex(B.index); B['poteau']=(rt.get('missedShotGoalpost',0)+rt.get('missedShotCrossbar',0)).reindex(B.index); B['bloqe']=rt.shotAttemptsBlocked.reindex(B.index) if 'shotAttemptsBlocked' in rt else 0
B=B.fillna(0); q3=sum((B.reset_index().assign(season=lambda z:z.season+k).set_index(['pid','season'])*.5**k).reindex(P.key if hasattr(P,'key') else key).fillna(0) for k in(0,1,2)); q3.index=D.index
def tz(n,d,k): m=n.groupby(g).transform('sum')/d.groupby(g).transform('sum').clip(lower=1e-9); return (n+k*m)/(d+k)
N={'fin_avance':tz(q3.fdp,q3.tot,20*3600),'fin_retard':tz(q3.fdm,q3.tot,20*3600),'part_dn':tz(q3.sh,q3.tot,20*3600),'mises_def':tz(q3.ozd,q3.ev,20*3600),'mises_off':tz(q3.ozo,q3.ev,20*3600),'gagne_mises':tz(q3.fw,q3.ft,200),'mises_z_def':tz(q3.fdz,q3.tot/3600,10),'mises_z_off':tz(q3.foz,q3.tot/3600,10),'coups':tz(q3.hit,q3.tot/3600,10),'poteaux':tz(q3.poteau,q3.tot/3600,30),'ouvert_off':tz(q3.xf4,q3.q4/3600,2),'ouvert_def':tz(q3.xa4,q3.q4/3600,2),'part_ouvert':tz(q3.q4,q3.tot,20*3600)}
for k,v in N.items(): z=v.groupby(g); F[k]=((v-z.transform('mean'))/z.transform('std')).fillna(0)
YR=range(2016,2020) if QUAND=='dev' else range(2020,2026); base={k:list(v) for k,v in CASES.items()}
def val(k): y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&D.season.isin(YR)&(D.gp>=20); return cw(pos(k,YR)[ok].astype(float),y[ok],w[ok],D.isD[ok])
co=lambda z,i=slice(None):(lambda p,t,w:(w*p*t).sum()/np.sqrt((w*p*p).sum()*(w*t*t).sum()))(z.p.values[i],z.y.values[i],z.w.values[i])
def avec(k,L): CASES[k]=base[k]+[a for a,_ in L]; [SENS[k].__setitem__(a,s) for a,s in L]; r=val(k); CASES[k]=base[k]; return r
FAMN={'fin de match':['fin_avance','fin_retard','part_dn'],'mises en jeu':['gagne_mises','mises_z_def','mises_z_off'],'role de zone':['mises_def','mises_off'],'physique':['coups'],'poteaux':['poteaux'],'glace ouverte':['ouvert_off','ouvert_def','part_ouvert']}
if QUAND=='dev':
    ch={}
    for k in CASES:
        b=co(val(k)); L=[]; o=[]
        for f,ms in FAMN.items():
            best=[]
            for m_ in ms:
                a=max((co(avec(k,[(m_,s)]))-b,s) for s in(1.,-1.))
                if a[0]>.0003: best.append((m_,a[1]))
            if best: e=co(avec(k,best))-b; o.append(f'{f} {e:+.4f}'); L+=best if e>.001 else []
        t=co(avec(k,L))-b if L else 0; ch[k]=L; print(f'{k:11s} base {b:.4f} | '+', '.join(o)+f' | toutes {t:+.4f} {L}',flush=True)
    (ICI/'choix_familles.json').write_text(json.dumps(ch))
else:
    rng=np.random.default_rng(6); ch=json.loads((ICI/'choix_familles.json').read_text())
    for k,L in ch.items():
        if not L: continue
        a,b=val(k),avec(k,[tuple(x) for x in L]); ids,inv=np.unique(D.pid[a.index],return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; d=[co(b,i)-co(a,i) for i in (np.concatenate([gr[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(200))]; st=sum(co(b,(b.s==s).values)>co(a,(a.s==s).values) for s in YR); print(f'{k:11s} base {co(a):.4f} avec {co(b):.4f} ecart {co(b)-co(a):+.4f} [{np.percentile(d,2.5):+.4f};{np.percentile(d,97.5):+.4f}] {st}/6 {[x[0] for x in L]}',flush=True)