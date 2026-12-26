"""Comportement des 12 équipes au ballottage, saison 2026-27 (archive LAB Transactions + journaux de matchs LNH).
« Émergence » : un patineur NON POSSÉDÉ dont les FP/match sur ses 7 derniers matchs (5 au moins) atteignent le niveau du 228e patineur de la ligue.
Délai : jours entre l'émergence (date du match qui la déclenche) et le premier ajout par une équipe."""
import json, unicodedata, re, numpy as np, pandas as pd
def nk(s): s = unicodedata.normalize('NFD', str(s)).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
A = pd.read_pickle('/home/claude/lab/tx/archive.pkl'); E = pd.read_pickle('/home/claude/lab/tx/ownership_events.pkl'); NM = json.load(open('/home/claude/lab/tx/team_ids.json'))
G = pd.read_pickle('/home/claude/lab/tx/cur_logs.pkl').sort_values(['pid', 'gameDate'])
G['key'] = G.name.map(nk)
season = G.groupby('pid').agg(gp=('fp', 'size'), fpg=('fp', 'mean'))
TH = season[season.gp >= 10].fpg.nlargest(228).min(); print(f'seuil « repêchable » cette saison (228e patineur, 10 matchs et +) : {TH:.2f} FP/match')
# --- 1. activité des équipes : ajouts réels (agents libres + ballottage exécutés), par semaine
X = A[(A.status == 'EXECUTED') & A.type.isin(['FREEAGENT', 'WAIVER']) & (A.item == 'ADD')].copy()
X['t'] = pd.to_datetime(X.date.where(X.date != '', X.prop)); X = X[X.t >= '2026-10-06']; X['wk'] = ((X.t - pd.Timestamp('2026-10-05')).dt.days // 7) + 1
W = A[A.type == 'WAIVER'].drop_duplicates('txid')
print(f'\najouts exécutés depuis le 6 oct. : {len(X)} ({X.wk.max()} semaines) · réclamations au ballottage : {len(W)} dont exécutées {int((W.status == "EXECUTED").sum())}, échouées {int(W.status.str.startswith("FAILED").sum())}, annulées {int((W.status == "CANCELED").sum())}, en attente {int((W.status == "PENDING").sum())}')
wk = X.groupby(['team', 'wk']).size().unstack(fill_value=0)
prof = pd.DataFrame({'équipe': [NM[t][:26] for t in wk.index], 'ajouts': wk.sum(1).values, 'par sem.': wk.mean(1).round(1).values, 'max sem.': wk.max(1).values,
                     'sem. sans ajout': (wk == 0).sum(1).values, 'réclamations': [int((W.team == t).sum()) for t in wk.index]}).sort_values('ajouts', ascending=False)
print(prof.to_string(index=False))
# --- 2. propriété des joueurs dans le temps (ID ESPN → intervalles)
own = {}; cur = {}
for r in E.sort_values('t').itertuples():
    if r.item in ('DRAFT', 'ADD', 'TRADE'): 
        if r.pid in cur and cur[r.pid][0] != (r.to or r.team): own.setdefault(r.pid, []).append((cur[r.pid][1], r.t, cur[r.pid][0]))
        if r.pid not in cur or cur[r.pid][0] != (r.to or r.team): cur[r.pid] = ((r.to or r.team), r.t)
    elif r.item == 'DROP' and r.pid in cur: own.setdefault(r.pid, []).append((cur[r.pid][1], r.t, cur[r.pid][0])); cur.pop(r.pid)
for p, (t, s) in cur.items(): own.setdefault(p, []).append((s, pd.Timestamp('2030-01-01'), t))
espn_name = E.drop_duplicates('pid').set_index('pid').name.map(nk).to_dict(); key2espn = {v: k for k, v in espn_name.items()}
def owned(espn, t): return any(a <= t < b for a, b, _ in own.get(espn, []))
adds = X.assign(key=X.name.map(nk))
# --- 3. émergences de joueurs non possédés et délai avant ramassage
ev = []
for pid, d in G.groupby('pid'):
    k = d.key.iloc[0]; e = key2espn.get(k); f = d.fp.values; dates = d.gameDate.values
    i = 5
    while i < len(f):
        r7 = f[max(0, i - 6):i + 1].mean()
        t = pd.Timestamp(dates[i]) + pd.Timedelta(hours=23)
        if r7 >= TH and t >= pd.Timestamp('2026-10-14') and not (e and owned(e, t)):
            nxt = adds[(adds.key == k) & (adds.t > t - pd.Timedelta(hours=23))].sort_values('t').head(1)
            after = d[d.gameDate > dates[i]]
            ev.append(dict(name=d.name.iloc[0], pos=d.pos.iloc[0], t=t, r7=r7, picked=len(nxt) > 0, by=NM.get(str(nxt.team.iloc[0]), '?')[:26] if len(nxt) else '',
                           days=(nxt.t.iloc[0] - t).total_seconds() / 86400 if len(nxt) else np.nan, fpg_after=after.fp.mean() if len(after) else np.nan, n_after=len(after)))
            # attendre que le joueur soit ramassé ou retombe avant de compter une nouvelle émergence
            j = i + 1
            while j < len(f) and f[max(0, j - 6):j + 1].mean() >= TH and not (e and owned(e, pd.Timestamp(dates[j]))): j += 1
            i = j
        i += 1
V = pd.DataFrame(ev); V.to_pickle('/home/claude/lab/tx/emergences.pkl')
print(f'\némergences de joueurs non possédés : {len(V)} · ramassés ensuite : {int(V.picked.sum())} ({V.picked.mean():.0%})')
p = V[V.picked]
print(f'délai avant ramassage (jours) : médiane {p.days.median():.1f} · 25 % {p.days.quantile(.25):.1f} · 75 % {p.days.quantile(.75):.1f} · ramassés en moins de 24 h {(p.days < 1).mean():.0%} · en 3 jours {(p.days < 3).mean():.0%} · en 7 jours {(p.days < 7).mean():.0%}')
print('déjà ramassés AVANT d\'atteindre le seuil (anticipation) :', int((p.days < 0).sum()))
print('\nqui ramasse les joueurs qui émergent :'); print(p.by.value_counts().to_string())
print(f'\nproduction APRÈS émergence : ramassés {p.fpg_after.mean():.2f} FP/match · jamais ramassés {V[~V.picked].fpg_after.mean():.2f} (seuil {TH:.2f})')
q = V[~V.picked].sort_values('r7', ascending=False).head(8); print('émergences jamais ramassées (les plus fortes) :', ' · '.join(f'{r.name} {r.t:%d/%m} ({r.r7:.1f}→{r.fpg_after:.1f} sur {r.n_after})' for r in q.itertuples()))
print('ramassés les plus vite :', ' · '.join(f'{r.name} {r.days:.1f} j par {r.by}' for r in p.sort_values('days').head(6).itertuples()))
# --- 4. part des ajouts qui visent un joueur « chaud » (7 derniers matchs ≥ seuil au moment de l'ajout)
def hot(r):
    d = G[(G.key == r.key) & (G.gameDate < r.t.normalize())]
    return d.fp.tail(7).mean() if len(d) >= 3 else np.nan
adds['r7'] = adds.apply(hot, axis=1)
print('\npart des ajouts visant un joueur au-dessus du seuil sur ses 7 derniers matchs, par équipe :')
print(adds.groupby('team').agg(ajouts=('r7', 'size'), chaud=('r7', lambda x: (x >= TH).mean())).rename(index=lambda t: NM[t][:26]).sort_values('ajouts', ascending=False).round(2).to_string())
