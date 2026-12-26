# Disponibilite : etat a la date T, matchs joues apres T (0 compris)
import pandas as pd, numpy as np, json, glob, os
L='/home/claude/lab/'
m=pd.read_pickle(L+'lu_games.pkl')[['pid','gameId','team','season','date','icetime__all']]
m['dt']=pd.to_datetime(m.date); m=m[m.gameId.astype(str).str[4:6]=='02']
bio={int(os.path.basename(f)[:-5]):json.load(open(f)) for f in glob.glob(L+'bios2/*.json')}
tg=pd.read_pickle(L+'tg.pkl'); tg=tg[tg.gameId.astype(str).str[4:6]=='02'].copy(); tg['dt']=pd.to_datetime(tg.date)
car=m.groupby(['pid','season']).size().unstack(fill_value=0)
rows=[]
for s in range(2015,2026):
    ms=m[m.season==s]; ts=tg[tg.season==s]
    prevgp=car[s-1] if s-1 in car else pd.Series(dtype=float); prev2=car[s-2] if s-2 in car else pd.Series(dtype=float)
    prevteam=tg[tg.season==s-1].groupby('team').size()
    for (yo,mo) in [(0,11),(0,12),(1,1),(1,2),(1,3)]:
        T=pd.Timestamp(s+yo,mo,1); bef=ms[ms.dt<T]; aft=ms[ms.dt>=T]
        tb=ts[ts.dt<T].groupby('team').size(); ta=ts[ts.dt>=T].groupby('team').size()
        if ta.sum()==0: continue
        gp=bef.groupby('pid').size(); gp=gp[gp>=5]
        last=bef.sort_values('dt').groupby('pid').tail(1).set_index('pid')
        toi=bef.groupby('pid').icetime__all.mean()/60
        # matchs de l'equipe actuelle avant T (ordre) pour presence recente et serie d'absences
        tgames={t:g.sort_values('dt').gameId.tolist() for t,g in ts[ts.dt<T].groupby('team')}
        played=bef.groupby('pid').gameId.apply(set)
        y=aft.groupby('pid').size()
        cs=car.loc[:, [c for c in car.columns if c<s]].sum(axis=1) if any(c<s for c in car.columns) else pd.Series(dtype=float)
        for pid in gp.index:
            team=last.loc[pid,'team']; tl=tgames.get(team,[]); pl=played[pid]
            l10=tl[-10:]; pres10=np.mean([g in pl for g in l10]) if l10 else np.nan
            streak=0
            for g in reversed(tl):
                if g in pl: break
                streak+=1
            b=bio.get(int(pid),{}); bd=pd.to_datetime(b.get('b')) if b.get('b') else pd.NaT
            rows.append(dict(pid=pid,season=s,T=T,mois=mo,team=team,R=int(ta.get(team,0)),tgp=int(tb.get(team,0)),gp=int(gp[pid]),
                rate=gp[pid]/max(tb.get(team,1),1),pres10=pres10,streak=streak,toi=toi[pid],
                prev=float(prevgp.get(pid,0)),prev2=float(prev2.get(pid,0)),car=float(cs.get(pid,0)),
                age=(T-bd).days/365.25 if pd.notna(bd) else np.nan,D=int(b.get('pos')=='D'),y=int(y.get(pid,0))))
d=pd.DataFrame(rows); d['y']=np.minimum(d.y,d.R)  # echanges : ne pas depasser les matchs restants de l'equipe
d.to_pickle(L+'av_data.pkl'); print(d.groupby('season').size().to_dict()); print(d[['R','y','rate','streak','age']].describe().round(2).to_string())
print('joueurs a 0 match apres T:',(d.y==0).mean().round(3))
