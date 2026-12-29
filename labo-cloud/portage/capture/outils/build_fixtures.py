"""Donnees d'essai pour test_capture.js : les MEMES entrees que la capture Python (d11.load, g10.load_gl, calendriers de d11 / g10),
mises dans la forme des sources de l'app (rapports par match de l'API stats LNH, calendrier api-web, onglet PJ Courant).
Sortie : lab/journal_modeles/capture_test/fixtures_<lundi>.json.gz
  sk : lignes skater/summary + realtime + timeonice par match (ppTimeOnIce = null quand Python l'a manquant : matchs des boxscores)
  gk : lignes goalie/summary par match ; sched : matchs de saison reguliere (gameId, date, home, away) ; pj : PJ Courant reconstitue
Usage : python3 build_fixtures.py [LUNDI=2026-12-28]   (aucune requete reseau : calendriers en cache du labo)"""
import os, sys, json, gzip
sys.path.insert(0, '/home/claude/labo-cloud-wt/labo-cloud/journal_modeles')
import numpy as np, pandas as pd
import maj_donnees as MD
MD.HIER = '2999-01-01'                                   # jamais de rafraichissement reseau : calendriers du labo seulement
import d11, g10
MON = pd.Timestamp(sys.argv[1] if len(sys.argv) > 1 else '2026-12-28'); S = d11.season_of(MON)
sk, tg = d11.load(); sk = sk[(sk.season == S) & (sk.date < MON)]
gl = g10.load_gl(); gl = gl[(gl.season == S) & (gl.date < MON)]
nn = lambda v: None if pd.isna(v) else (int(v) if float(v).is_integer() else float(v))
SK = [dict(gameId=int(r.gameId), gameDate=r.date.date().isoformat(), playerId=int(r.pid), skaterFullName=r.name, teamAbbrev=r.team,
           positionCode='D' if r.grp == 'D' else 'C', goals=int(r.g), assists=int(r.a), ppPoints=int(r.ppp), shPoints=int(r.shp), shots=int(r.sog),
           timeOnIcePerGame=nn(r.toi), hits=int(r.hit), blockedShots=int(r.blk), ppTimeOnIce=nn(r.pptoi)) for r in sk.itertuples()]
GK = [dict(gameId=int(r.gameId), gameDate=r.date.date().isoformat(), playerId=int(r.gid), goalieFullName=r.goalieFullName, teamAbbrev=r.team,
           gamesStarted=int(r.gamesStarted), goalsAgainst=int(r.goalsAgainst), shotsAgainst=int(r.shotsAgainst), wins=int(r.wins)) for r in gl.itertuples()]
# calendrier : celui de g10 (saison + 13 jours apres le lundi), complete par la semaine de d11 si besoin
A = g10.full_sched(S, MON)[['gameId', 'date', 'home', 'away']].copy(); A['date'] = A.date.astype(str).str[:10]
W = d11.sched_week(MON)
wk = A[(A.date >= MON.date().isoformat()) & (A.date <= (MON + pd.Timedelta(days=6)).date().isoformat())]
assert sorted(wk.gameId) == sorted(W.gameId.unique()), 'calendriers d11 et g10 differents'
SCH = [dict(gameId=int(r.gameId), date=r.date, home=r.home, away=r.away) for r in A.drop_duplicates('gameId').itertuples()]
# PJ Courant reconstitue a partir des lignes app du journal (FP/match a 3 decimales) : seule source disponible
app = pd.read_csv(f'/home/claude/labo-cloud-wt/labo-cloud/journal/{MON.date().isoformat()}_hebdo_app.csv')
PJ = {str(int(r['id LNH'])): {'fpg': float(r['FP/match'])} for _, r in app.iterrows()}
PJ['_lg'] = {'F': {'r21': 0.5}}
out = dict(lundi=MON.date().isoformat(), sk=SK, gk=GK, sched=SCH, pj=PJ)
f = f'/home/claude/lab/journal_modeles/capture_test/fixtures_{MON.date().isoformat()}.json.gz'
with gzip.open(f, 'wt', encoding='utf-8') as o: json.dump(out, o, ensure_ascii=False)
print(len(SK), 'lignes patineurs ;', len(GK), 'gardiens ;', len(SCH), 'matchs au calendrier ;', len(PJ) - 1, 'PJ ->', f)
