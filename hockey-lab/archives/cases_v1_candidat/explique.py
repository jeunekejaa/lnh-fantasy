"""Le raisonnement derriere chaque case : familles, raison de chaque poids, traduction de la note en vraies unites, ce qui monte ou baisse le joueur.
Lancer apres notes.py -> lab/cases_v1/explique.json (lu par fiches_v1). Aucun changement aux notes."""
import sys,json; S0=2026; sys.argv=['x','dev']; from positif import *; from textes import FAM,LIB
YR=range(2020,2026); CAS={k:list(v) for k,v in CASES.items()}; OK=(D.season==S0)&(D.gp>=20); f=lambda x,n=1:f'{abs(x):.{n}f}'.replace('.',',')
def score(k,p): y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&D.season.isin(YR)&(D.gp>=20); q=cw(p[ok].astype(float),y[ok],w[ok],D.isD[ok]); return (q.w*q.p*q.y).sum()/np.sqrt((q.w*q.p**2).sum()*(q.w*q.y**2).sum())
def seule(k,m,d): y,w,mn,_=T[k]; ok=y.notna()&(w>mn)&D.season.isin(YR)&(D.gp>=20)&(D.isD==d); q=cw(F.loc[ok,m]*SENS[k][m],y[ok],w[ok],D.isD[ok]); return float((q.w*q.p*q.y).sum()/np.sqrt((q.w*q.p**2).sum()*(q.w*q.y**2).sum()))
def raison(m,dedans,d,sl,meilleure):                                           # pourquoi ce poids : calcule, pas invente
    z=(D.gp>=20)&(D.isD==d); r=F.loc[z,dedans].corrwith(F.loc[z,m]).drop(m).abs().sort_values(ascending=False); v,x=(r.index[0],r.iloc[0]) if len(r) else (None,0)
    a='C’est la statistique qui annonce le mieux la suite.' if m==meilleure else 'Seule, elle annonce bien la suite.' if sl>=.4 else 'Seule, elle annonce un peu la suite.' if sl>=.2 else 'Seule, elle annonce peu la suite.'
    n=int((r>=.7).sum()); return a+(f' Mais elle dit presque la même chose que {n} autres lignes, donc elles se partagent le poids.' if n>1 else f' Mais elle dit presque la même chose que « {LIB[v]} », donc elles se partagent le poids.' if n==1 else f' Elle recoupe en partie « {LIB[v]} ».' if x>=.5 else ' Elle dit quelque chose que les autres ne disent pas.')
MIN=dict(chances='toi_ev_m',passes='toi_m',avantage='toi_pp_m',attaque='toi_ev_m',defense='toi_ev_m',discipline='toi_m')
def vrai(k,x,qui):
    p='de plus' if x>=0 else 'de moins'; n=f(x)
    if abs(x)<.05: return f'En vrai, sur 84 matchs, il est pareil à {qui} avec le même temps de jeu.'
    t=dict(chances=f'ses buts attendus et ses premières passes, additionnés à 5 contre 5, donnent environ {n} but {p}',finition=f'il marque environ {n} but{"s" if abs(x)>=2 else ""} {p} avec les mêmes tirs',passes=f'il fait environ {n} première{"s" if abs(x)>=2 else ""} passe{"s" if abs(x)>=2 else ""} {p}',avantage=f'il produit environ {n} but ou première passe {p} en avantage numérique',attaque=f'son équipe crée environ {n} but attendu {p} avec lui, à 5 contre 5',defense=f'son équipe accorde environ {n} but attendu {p} avec lui, à 5 contre 5',discipline=f'son solde de punitions (provoquées moins prises) est {"meilleur" if x>=0 else "pire"} d’environ {n}')[k]
    if abs(x)>=2: t=t.replace(' but de',' buts de').replace(' but attendu',' buts attendus').replace('but ou première passe','buts ou premières passes')
    return f'En vrai, sur 84 matchs, {t}. C’est une estimation, comparée à {qui}'+(' ayant autant de tirs.' if k=='finition' else ' avec le même temps de jeu.')
out={'cases':{},'joueurs':{int(p):{} for p in D.pid[OK]}}
for k in CAS:
    base=score(k,pos(k,YR)); wf=pos(k,range(2016,2026)); p,K=pos(k,range(S0,S0+1),True); y,w,mn,_=T[k]; perte={}
    for a,_t,v in FAM[k]: CASES[k]=[m for m in CAS[k] if m not in v]; perte[a]=score(k,pos(k,YR))-base
    CASES[k]=CAS[k]; assert sorted(m for _a,_t,v in FAM[k] for m in v)==sorted(CAS[k]),k
    for d in (0,1):
        qui='un défenseur moyen' if d else 'un attaquant moyen'; c=K[d]; t=sum(map(abs,c.values())); W={m:round(100*abs(c[m])/t) for m in CAS[k]}; ded=[m for m in CAS[k] if W[m]>0]; sl={m:seule(k,m,d) for m in ded}; top=max(sl,key=sl.get)
        L=[dict(nom=a,pourquoi=b,poids=sum(W[m] for m in v),avant=round(base,3),sans=round(base+perte[a],3),stats=[(LIB[m],W[m],raison(m,ded,d,sl[m],top)) for m in sorted(v,key=lambda m:-W[m]) if W[m]>0]) for a,b,v in FAM[k]]; out['cases'][f'{k}{d}']=sorted([x for x in L if x['poids']>0],key=lambda x:-x['poids'])
        # traduction : pente de la vraie valeur sur la note predite, saisons passees jamais vues par le modele
        o=y.notna()&(w>mn)&(D.gp>=20)&D.season.between(2016,2025)&(D.isD==d); h=D.season[o]; cc=lambda s:s-(s*w[o]).groupby(h).transform('sum')/w[o].groupby(h).transform('sum'); a,b=cc(wf[o]),cc(y[o]); pente=(w[o]*a*b).sum()/(w[o]*a*a).sum()
        z=OK&(D.isD==d); q=p[z]; ww=D.gp[z]*D[MIN.get(k,'toi_m')][z]; ec=(q-(q*ww).sum()/ww.sum())*pente; rg=q.rank(ascending=k=='defense',method='min').astype(int); FF=F.loc[z,CAS[k]]; ct=(FF-FF.mean())*pd.Series({m:c[m]*(-1 if k=='defense' else 1) for m in CAS[k]})
        for i in q.index:
            j=D.loc[i]; x=ec[i]/100*A.a_tir[i]/A.gp[i]*84 if k=='finition' else ec[i]*j[MIN[k]]*84/60; s=ct.loc[i].sort_values(); s=s[[m for m in s.index if W[m]>0]]; sd=ct.sum(axis=1).std()
            out['joueurs'][int(j.pid)][k]=dict(rang=int(rg[i]),n=int(z.sum()),vrai='Il joue trop peu en avantage numérique pour traduire la note en buts.' if k=='avantage' and j.toi_pp_m<.5 else vrai(k,float(x),qui),monte=[LIB[m] for m in s.index[::-1][:3] if s[m]>.08*sd],baisse=[LIB[m] for m in s.index[:3] if s[m]<-.08*sd],x=round(float(x),2))
(R/'lab/cases_v1/explique.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf-8')
for pid in (8481540,8478402,8480069): print(pid); [print('  ',k,v['rang'],'/',v['n'],v['vrai'],'| +',v['monte'],'| -',v['baisse']) for k,v in out['joueurs'][pid].items()]
for k in ('chances0','finition0','finition1'):
    for a in out['cases'][k]: print(k,a['nom'],a['poids'],a['avant'],'->',a['sans'],a['stats'])
X=pd.DataFrame({p:{k:v['x'] for k,v in z.items()} for p,z in out['joueurs'].items()}).T; print(X.describe().round(1).to_string())
