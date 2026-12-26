"""EXPLORATION, apres lecture de la confirmation (pas une preuve) : pente de la finition seule, et effet d'une correction d'echelle apprise sur 2018-2020 seulement."""
import sys,pathlib; W=pathlib.Path(sys.argv[1]); src=(W/'ligue_v1/ligue.py').read_text(encoding='utf-8').split("print('\\nA. LA DEFENSE")[0]; sys.argv=['x','conf']; __file__=str(W/'ligue_v1/ligue.py'); exec(src)
E['fin']=E.tir+E.tan; E['gx']=E.gf-E.xgf
for n_,ys in(('2018-2020',DEV),('2021-2025',CONF)):
    f=E[E.season.isin(ys)]; fn=lambda f:ols(f,'gx',['fin']); r=fn(f); b=boot(f,fn); print(f'{n_} pente de la finition {r[0]:.2f} [{b[0][0]:.2f};{b[1][0]:.2f}]')
f=E[E.season.isin(DEV)]; ka,kd,kf=ols(f,'xgf',['ax','pun'])[0],ols(f,'xga',['df','pun'],-1)[0],ols(f,'gx',['fin'])[0]; print(f'multiplicateurs appris sur 2018-2020 : attaque {ka:.2f} defense {kd:.2f} finition {kf:.2f}')
v=E[E.season.isin(CONF)].copy(); v['avant']=v.att+v.df+v.pun; v['apres']=ka*v.ax+kd*v.df+kf*v.fin+v.pun; v['dg']=v.gf-v.ga; c=lambda f,a:ce(f,a).corr(ce(f,'dg')); b=boot(v,lambda f:c(f,'apres')-c(f,'avant')); print(f"equipes 2021-2025, lien avec la diff. de buts : avant {c(v,'avant'):.3f} apres {c(v,'apres'):.3f} ecart [{b[0]:+.3f};{b[1]:+.3f}]")
n=pd.read_csv(W/'donnees_xg/valeur_globale_2026-27.csv',encoding='utf-8-sig'); n['t2']=ka*(n.jo+n.an)+kd*(n.jd+n.dn)+kf*n.finition+n.pun; n['r2']=n.groupby('isD').t2.rank(ascending=False).astype(int); n['ov2']=echelle(n.t2,n.isD)
print(n[n.isD==1].nsmallest(16,'r2')[['joueur','rang','ov','r2','ov2','t2']].round(1).to_string(index=False)); print(n[n.pid.isin([8476958,8481540,8478402,8477934])][['joueur','rang','ov','r2','ov2']].round(1).to_string(index=False))
