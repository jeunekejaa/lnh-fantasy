"""Tables pretes pour les cartes : joueurs, gardiens, equipes, par saison. Sortie : donnees_xg/*.csv"""
import gzip, json, numpy as np, pandas as pd
from paths import LAB, OUT, ROOT; from post import post
Y=[y for y in range(2012,2027) if (OUT/f'xg_{y}.parquet').exists()];   # (chaine) saisons presentes
D=OUT/'donnees_xg'; D.mkdir(exist_ok=True)
s=post(Y); s.to_parquet(OUT/'xg_final.parquet'); J=pd.concat([pd.read_parquet(OUT/f'jm_{y}.parquet') for y in Y])
nom={}; ab={}
for y in Y:
    for f in sorted((LAB/f'nhl_raw/{y}').glob('*.json.gz'))[::12 if y<2026 else 3]:
        p=json.load(gzip.open(f,'rt',encoding='utf-8'))['pbp']
        for r in p['rosterSpots']: nom[r['playerId']]=r['firstName']['default']+' '+r['lastName']['default']
        for k in('homeTeam','awayTeam'): ab[(y,p[k]['id'])]=p[k]['abbrev']
for pid,g_ in J[~J.pid.isin(list(nom))].drop_duplicates('pid')[['pid','game']].itertuples(index=False):
    if pid in nom: continue
    for r in json.load(gzip.open(LAB/f'nhl_raw/{g_//1000000}/{g_}.json.gz','rt',encoding='utf-8'))['pbp']['rosterSpots']: nom.setdefault(r['playerId'],r['firstName']['default']+' '+r['lastName']['default'])
ev=(s.sk_for==5)&(s.sk_ag==5)&(s.en==0)&(s.own_en==0); pp=(s.sk_for>s.sk_ag)&(s.en==0)&(s.own_en==0); n=s[s.en==0]; k=['season','shooter']
j=J.groupby(['season','pid']).agg(equipe=('team','last'),pos=('pos','last'),mj=('game','nunique'),toi=('toi','sum'),toi_ev=('toi_ev','sum'),toi_pp=('toi_pp','sum'),B=('G','sum'),A1=('A1','sum'),A2=('A2','sum'))
j=j.join(n.groupby(k).agg(tirs_nb=('goal','size'),B_filet_garde=('goal','sum'),ixG=('xg_cal','sum')).rename_axis(['season','pid'])).join(s[ev].groupby(k).xg_cal.sum().rename('ixG_5c5').rename_axis(['season','pid'])).join(s[pp].groupby(k).xg_cal.sum().rename('ixG_AN').rename_axis(['season','pid'])).join(n[(n.xg_cal>=.15)].groupby(k).size().rename('grosses_chances').rename_axis(['season','pid']))
for P,c in(('F','xGF_5c5'),('A','xGA_5c5')):
    L=pd.concat([s.loc[ev,['season','xg_cal',f'{P}{i}']].rename(columns={f'{P}{i}':'pid'}) for i in range(6)]); j[c]=L[L.pid>0].groupby(['season','pid']).xg_cal.sum()
j=j.fillna(0); last=n[n.shooter>0].sort_values('game').groupby(k).mult.last().rename_axis(['season','pid']); j['finition']=last.reindex(j.index)   # multiplicateur de talent, historique anterieur au dernier match
j['ixG_60']=j.ixG*3600/j.toi; j['ixG_5c5_60']=j.ixG_5c5*3600/j.toi_ev; j['ixG_AN_60']=j.ixG_AN*3600/j.toi_pp.where(j.toi_pp>1800); j['xG_pct_5c5']=100*j.xGF_5c5/(j.xGF_5c5+j.xGA_5c5); j['B_moins_xG']=j.B_filet_garde-j.ixG
j=j.reset_index(); j['joueur']=j.pid.map(nom); j['equipe']=[ab.get((y,t),t) for y,t in zip(j.season,j.equipe)]; j=j[j.pos!='G']
for c in('toi','toi_ev','toi_pp'): j[c]=(j[c]/60).round(0)
c0=['season','pid','joueur','equipe','pos','mj']; j[c0+[c for c in j if c not in c0]].round(3).to_csv(D/'joueurs.csv',index=False,encoding='utf-8-sig')
g=s[(s.en==0)&(s.goalie>0)]; gg=g.groupby(['season','goalie']).agg(equipe=('opp','last'),mj=('game','nunique'),tirs_nb=('goal','size'),BC=('goal','sum'),xBC=('xg_cal','sum')).reset_index(); gg['buts_sauves']=gg.xBC-gg.BC; gg['buts_sauves_par_match']=gg.buts_sauves/gg.mj; gg['gardien']=gg.goalie.map(nom); gg['equipe']=[ab.get((y,t),t) for y,t in zip(gg.season,gg.equipe)]; gg.round(3).to_csv(D/'gardiens.csv',index=False,encoding='utf-8-sig')
a=s[ev].groupby(['season','team']).agg(xGF=('xg_cal','sum'),BF=('goal','sum')); b=s[ev].groupby(['season','opp']).agg(xGA=('xg_cal','sum'),BA=('goal','sum')).rename_axis(['season','team']); e=a.join(b); e['xG_pct_5c5']=100*e.xGF/(e.xGF+e.xGA); e['mj']=s.groupby(['season','team']).game.nunique(); e['xG_AN']=s[pp].groupby(['season','team']).xg_cal.sum(); e=e.reset_index(); e['equipe']=[ab.get((y,t),t) for y,t in zip(e.season,e.team)]; e.round(3).to_csv(D/'equipes.csv',index=False,encoding='utf-8-sig')
print(len(j),len(gg),len(e),'noms manquants',j.joueur.isna().mean().round(4)); q=j[j.season==2026]
print(q.nlargest(12,'ixG')[['joueur','equipe','mj','B','ixG','ixG_AN','B_moins_xG','finition','xG_pct_5c5']].round(2).to_string(index=False)); print(gg[(gg.season==2026)].nlargest(6,'buts_sauves')[['gardien','equipe','mj','BC','xBC','buts_sauves']].round(1).to_string(index=False)); print(e[e.season==2026].nlargest(6,'xG_pct_5c5')[['equipe','mj','xG_pct_5c5']].round(1).to_string(index=False))
