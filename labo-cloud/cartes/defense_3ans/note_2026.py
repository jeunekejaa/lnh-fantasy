"""Note 2026-27 (echelle 0-100 des cartes, defenseurs, >=20 matchs) : actuelle (rev, ~defense_v2) vs f (moins l'equipe, beta choisi sur le passe) vs a (66/25/9 x temps)."""
import json,sys,numpy as np,pandas as pd; sys.path.insert(0,'/home/claude/hl/cases_v1'); from textes import echelle
o=pd.read_parquet('preds_mix.parquet'); D=pd.read_parquet('/home/claude/hl/lab/talent_v1/portrait.parquet'); o['gp']=D.gp.values; ix={(p,s):i for i,(p,s) in enumerate(zip(o.pid,o.season))}
J=[np.array([ix.get((p,s-k),-1) for p,s in zip(o.pid,o.season)]) for k in range(3)]
def mix(v):
    a=np.asarray(v,float); t=o.ctoi.values; num=0; den=0
    for l,j in zip((.66,.25,.09),J): x=np.where(j>=0,a[np.maximum(j,0)],np.nan); ww=l*np.where(j>=0,t[np.maximum(j,0)],0)*~np.isnan(x); num=num+ww*np.nan_to_num(x); den=den+ww
    return num/den
o['a_mix']=mix(o.rev_defense); m=(o.season==2026)&(o.isD==1)&(o.gp>=20); z=o[m].copy(); nm=pd.read_csv('/home/claude/hl/donnees_xg/joueurs.csv',encoding='utf-8-sig').drop_duplicates('pid',keep='last').set_index('pid').joueur
J2=json.load(open('/home/claude/hl/lab/revolution_v1/synthese/defense_v2.json'))['joueurs']; z['carte_v2']=[J2.get(str(p),{}).get('note',np.nan) for p in z.pid]; z['rang_v2']=[J2.get(str(p),{}).get('rang',np.nan) for p in z.pid]
g=pd.Series(1,z.index)
for c,col in(('rev','rev_defense'),('hors_sys','f_defense'),('3ans','a_mix')): z['note_'+c]=echelle(-z[col],g).round(1); z['rang_'+c]=(-z[col]).rank(ascending=False,method='min').astype(int)
z['joueur']=z.pid.map(nm); print('n defenseurs',len(z),'| corr note rev vs carte v2',round(z.note_rev.corr(z.carte_v2),3))
C=['joueur','carte_v2','rang_v2','note_rev','rang_rev','note_3ans','rang_3ans','note_hors_sys','rang_hors_sys']
print(z.sort_values('rang_hors_sys')[C].head(30).to_string(index=False)); print(z[z.pid.isin([8483457,8482245])][C].to_string(index=False))
z[['pid']+C].sort_values('rang_hors_sys').to_csv('note_defense_2026-27.csv',index=False,encoding='utf-8-sig')
