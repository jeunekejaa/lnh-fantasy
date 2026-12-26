"""Perles cachees : talent estime MOINS ce que les stats visibles laissent croire. Verifie ce qui leur est arrive ensuite, face a des joueurs aux memes stats visibles."""
from duel import *
YR=range(2017,2027)
vis=pr(BOX,'y_iso',YR); D['tal']=pr(NOUS,'y_iso',YR); D['talmp']=pr(MP,'y_iso',YR); D['cache']=D.tal-vis; D['cache_mp']=D.talmp-vis
for y in('y_net','y_xnet','y_pts','y_toi'): D['r_'+y]=D[y]-pr(BOX,y,YR)       # surprise par rapport a ce que les stats visibles annoncaient
D['zt']=D.groupby(['season','isD']).toi_ev_m.rank(pct=True); ok=D.season.between(2017,2025)&D.y_net.notna()&(D.n_d5>9000)&(D.gp>=30); Z=D[ok].copy()
rng=np.random.default_rng(2); ids,inv=np.unique(Z.pid,return_inverse=True); gr=[np.flatnonzero(inv==i) for i in range(len(ids))]; B=[np.concatenate([gr[k] for k in rng.integers(0,len(ids),len(ids))]) for _ in range(400)]
def ligne(m,nm):
    o=[]
    for y,f in(('r_y_net',1),('r_y_xnet',1),('r_y_pts',82/60*0+1),('r_y_toi',1)):
        v,w=Z[y].values,Z.n_d5.values; e=lambda i:np.average(v[i][m[i]],weights=w[i][m[i]]); a=e(np.arange(len(v))); b=[e(i) for i in B]; o.append(f'{a:+.3f} [{np.percentile(b,2.5):+.3f};{np.percentile(b,97.5):+.3f}]')
    print(f'{nm:44s} n={m.sum():4d} | buts/60 {o[0]} | xG/60 {o[1]} | points/60 {o[2]} | min/match {o[3]}')
print('Surprise la saison SUIVANTE (0 = exactement ce que les stats visibles annoncaient)')
r=Z.groupby('season').cache.rank(pct=True).values; q=Z.groupby('season').cache_mp.rank(pct=True).values; bas=(Z.zt<.67).values
ligne(r>.9,'10 % les plus sous-estimes (nous)'); ligne(q>.9,'10 % les plus sous-estimes (MoneyPuck)'); ligne((r>.9)&bas,'  idem nous, hors gros temps de glace'); ligne((q>.9)&bas,'  idem MoneyPuck, hors gros temps de glace'); ligne((r>.9)&(q<=.9),'vus par NOUS seulement'); ligne((q>.9)&(r<=.9),'vus par MONEYPUCK seulement'); ligne(r<.1,'10 % les plus surestimes (nous)')
c=(r>.9)&(Z.n_team!=Z.team).values; ligne(c,'sous-estimes (nous) qui changent d equipe')
print('part qui bat la prevision en buts/60 : perles',round((Z.r_y_net[r>.9]>0).mean(),3),'surestimes',round((Z.r_y_net[r<.1]>0).mean(),3),'| changent d equipe',round((Z.r_y_net[c]>0).mean(),3))
nm=pd.read_csv(ROOT/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid'); D['joueur']=D.pid.map(nm.joueur); D['eq']=D.pid.map(nm.equipe); D['minutes']=D.ctoi/D.gp/60; D['jeu']=D.isD.map({0:'A',1:'D'})
print('\nExemples passes, attaquants et defenseurs peu utilises, plus grosses perles par saison'); 
for s in range(2017,2025): k=D[(D.season==s)&(D.gp>=30)&(D.zt<.67)].nlargest(6,'cache'); print(s,', '.join(f'{a} ({p:.2f}->{(n if n==n else 0):.2f} pts/m)' for a,p,n in zip(k.joueur,k.pts,(k.n_G+k.n_A1+k.n_A2)/k.n_un)))
n=D[(D.season==2026)&(D.gp>=20)].copy(); n['rang_talent']=(n.groupby('isD').tal.rank(pct=True)*100).round(0); n['rang_visible']=(n.groupby('isD').pts.rank(pct=True)*100).round(0); n['rang_glace']=(n.groupby('isD').toi_ev_m.rank(pct=True)*100).round(0); n['age']=n.age.round(1)
c=['joueur','eq','jeu','age','gp','minutes','pts','tal','cache','rang_talent','rang_visible','rang_glace','ev_o0','ev_d0']; n[['pid']+c].sort_values('cache',ascending=False).round(3).to_csv(ROOT/'donnees_xg/talents_caches_2026-27.csv',index=False,encoding='utf-8-sig')
g=n[(n.rang_talent>=70)&(n.zt<.67)]
for l,t in(('A','ATTAQUANTS'),('D','DEFENSEURS')): print('\nPERLES 2026-27',t); print(g[g.jeu==l].nlargest(8,'cache')[c].round(2).to_string(index=False))
print('\nJEUNES (<24 ans)'); print(n[n.age<24].nlargest(8,'tal')[c].round(2).to_string(index=False)); print('\nLES PLUS SURESTIMES'); print(n[n.zt>.5].nsmallest(8,'cache')[c].round(2).to_string(index=False)); print('\nMEILLEUR TALENT 5c5'); print(n.nlargest(10,'tal')[c].round(2).to_string(index=False))
