"""Les jumeaux comme explication : (1) l'eventail de leurs 3 saisons suivantes contient-il le vrai resultat ? (DEV 2017-2019) (2) jumeaux des jeunes 2026-27."""
import sys; sys.argv=['style.py','dev','3']; from style import *
c=[]
for s in YR:
    te,a,d=jumeaux(s,'appris'); o=np.argsort(d,axis=1)[:,:40]; L=D.c_y_pts.values[a][o]; v=D.c_y_pts.values[te]; k=~np.isnan(v); q=np.percentile(L,[10,25,75,90],axis=1); c.append(pd.DataFrame(dict(j=jeune[te],n80=(v>=q[0])&(v<=q[3]),n50=(v>=q[1])&(v<=q[2]),dessus=v>q[3],dessous=v<q[0]))[k])
c=pd.concat(c); print('EVENTAIL points/60 sur 3 ans (vise 80 % / 50 %) tous',c.drop(columns='j').mean().round(3).to_dict(),len(c),'| jeunes',c[c.j].drop(columns='j').mean().round(3).to_dict(),int(c.j.sum()))
n=pd.read_csv(ROOT/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid').joueur; J=pd.read_csv(ROOT/'donnees_xg/jeunes_talents_2026-27.csv',encoding='utf-8-sig'); te=np.flatnonzero((D.season==2026)&D.pid.isin(J.pid)); te,a,d=jumeaux(2026,'appris',te); o=np.argsort(d,axis=1)[:,:40]
pm=lambda i:(D.n_G+D.n_A1+D.n_A2).values[i]/max(D.n_un.values[i],1); P3={}
f=pd.DataFrame(dict(pid=D.pid,season=D.season,pt=D.n_G+D.n_A1+D.n_A2,gp=D.n_un)); R=[]
for i,t in enumerate(te):
    r={'pid':D.pid.values[t],'joueur':n.get(D.pid.values[t]),'pts_match':round(D.pts.values[t],2)}; ap=[]; vus=set(); T=[]
    for x in a[o[i]]:
        p,s=D.pid.values[x],D.season.values[x]; z=f[(f.pid==p)&f.season.between(s,s+2)]; m=z.pt.sum()/max(z.gp.sum(),1); ap.append(m)
        if p not in vus and len(T)<4: vus.add(p); T.append(f'{n.get(p,p)} {s}-{(s+1)%100:02d} ({D.pts.values[x]:.2f}->{m:.2f})')
    r.update(bas=round(np.percentile(ap,10),2),milieu=round(np.median(ap),2),haut=round(np.percentile(ap,90),2),part_55=round(np.mean(np.array(ap)>=.55),2),proximite=round(float(np.sort(d[i])[:10].mean()),2),jumeaux=' ; '.join(T)); R.append(r)
R=pd.DataFrame(R); R.to_csv(ROOT/'donnees_xg/jumeaux_jeunes_2026-27.csv',index=False,encoding='utf-8-sig'); print('proximite mediane',R.proximite.median())
for q in('Viggo Björck','Oliver Moore','Zayne Parekh','Elias Salomonsson','Sam Dickinson','Scott Morrow','Matthew Schaefer','Jimmy Snuggerud','James Hagens','Beckett Sennecke'):
    for r in R[R.joueur==q].to_dict('records'): print({k:v for k,v in r.items() if k!='pid'})
