"""Note globale en buts ajoutes par 84 matchs, contre un joueur moyen de la meme position (moyenne ponderee par minutes). Formule « NOUS addition » figee dans GEL.md ; aucun nouveau reglage.
-> donnees_xg/valeur_globale_2026-27.csv
OVERALL (demande d'Ulysse) = le meme total, sur une echelle 0 = le pire, 50 = la moyenne, 100 = le meilleur de la position. Total = attaque + defense + punitions, tout en buts :
 attaque = jeu offensif 5c5 + finition + avantage num. ; defense = jeu defensif 5c5 + desavantage num. Le total n'a pas change."""
import sys,pathlib; R=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'talent_v1')); from duel import *
sys.path.insert(0,str(R/'cases_v1')); from textes import echelle
S0,PEN,K=2026,.22,20; D['tal']=pr(NOUS,'y_iso',range(2017,2027)); D['tal_o']=pr(NOUS,'n_so',range(2017,2027)); D['tal_d']=-pr(NOUS,'n_sd',range(2017,2027)); D['reste']=D.tal-D.tal_o-D.tal_d   # meme modele, cible coupee en deux ; le petit reste est partage
DV=pd.read_parquet(R/'lab/revolution_v1/synthese/defense_v2.parquet').set_index(['pid','season']).jd60.reindex(pd.MultiIndex.from_frame(D[['pid','season']])); D['jd_v1']=D.tal_d+D.reste/2; D['jd_v2']=pd.Series(DV.values,D.index).fillna(D.jd_v1)   # defense v2 (revolution_v1/synthese/defense_v2.py), accord d'Ulysse du 26 dec. 2026
f=D.mult-1; z=D.toi/3600; n=D.pd_60-D.pc_60; n=n-n.groupby([D.season,D.isD]).transform('mean')
C=pd.DataFrame(dict(jeu=D.tal_o+D.reste/2+D.jd_v2,jo=D.tal_o+D.reste/2,jd=D.jd_v2,tir=f*D.xev_60,an=D.pp_o0,tan=f*D.xpp_60,dn=-D.pp_d0,pun=PEN*n*z/(z+K))); M=dict(jeu='toi_ev_m',jo='toi_ev_m',jd='toi_ev_m',tir='toi_ev_m',an='toi_pp_m',tan='toi_pp_m',dn='toi_sh_m',pun='toi_m'); V=pd.DataFrame(index=D.index)
for c,m in M.items(): w=D[m]*D.gp; g=[D.season,D.isD]; V[c]=(C[c]-(C[c]*w).groupby(g).transform('sum')/w.groupby(g).transform('sum').clip(lower=1e-9))*D[m]/60*84
V['finition']=V.tir+V.tan; V['total']=V[[c for c in M if c not in('jo','jd')]].sum(axis=1); V['attaque']=V.jo+V.finition+V.an; V['defense']=V.jd+V.dn; assert ((V.attaque+V.defense+V.pun-V.total).abs().dropna()<1e-6).all(); E=D[['season','pid','isD','gp']].join(V[['jeu','jo','jd','finition','an','dn','pun','attaque','defense','total']]); E=E[E.gp>=20]
E['rang']=E.groupby(['season','isD']).total.rank(ascending=False,method='min').astype(int); E['n']=E.groupby(['season','isD']).total.transform('size')
for a,b in(('total','ov'),('attaque','ov_att'),('defense','ov_def')): E[b]=echelle(E[a],[E.season,E.isD])
nm=pd.read_csv(R/'donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid'); E['joueur']=E.pid.map(nm.joueur); E['equipe']=E.pid.map(nm.equipe)
o=E[E.season==S0].sort_values('total',ascending=False); c=['pid','joueur','equipe','isD','gp','rang','n','total','jeu','finition','an','dn','pun','jo','jd','attaque','defense','ov','ov_att','ov_def']; o[c].round(2).to_csv(R/'donnees_xg/valeur_globale_2026-27.csv',index=False,encoding='utf-8-sig')
if __name__=='__main__':
    for d in(0,1): print(o[o.isD==d].head(15)[c[1:3]+c[4:]].round(1).to_string(index=False)); print(o[o.isD==d].total.describe().round(1).to_dict())
    print(o[o.joueur.isin(['Cole Caufield','Nick Suzuki','Auston Matthews','Jackson Blake','Juraj Slafkovský','Ivan Demidov'])][c[1:3]+c[4:]].round(1).to_string(index=False)); print(o[o.isD==0].tail(6)[c[1:3]+c[4:]].round(1).to_string(index=False)); print('Caufield par saison',E[E.pid==8481540][['season','rang','n','total','jeu','finition']].round(1).to_string(index=False))