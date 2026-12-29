"""Cartes d'equipes : recree les 2 entrees de hl/fiches_v1/cartes.py absentes du cloud (aucun calcul de modele).
1) hl/lab/match_v3/matchs_<annee>.parquet (game, date, H, A, hab, aab) depuis /home/claude/lab/schedule.pkl
2) hl/donnees/nhl_stats/team_summary_2026.json : classement LNH (api-web /v1/standings/<date>) A LA DATE DES DONNEES du labo
   (dernier match de xg_final), pour que fiche et notes parlent du meme jour. Reprise : rien n'est retelecharge si le fichier existe
   pour la meme date (FORCE=1 pour refaire)."""
import os, json, time, pathlib, requests, pandas as pd
HL = pathlib.Path('/home/claude/hl'); MV = HL/'lab/match_v3'; MV.mkdir(parents=True, exist_ok=True)
s = pd.read_pickle('/home/claude/lab/schedule.pkl')
for y, z in s.groupby('season'):
    pd.DataFrame({'game': z.gameId.values, 'date': z.date.astype(str).values, 'H': z.home_id.values, 'A': z.away_id.values,
                  'hab': z.home.values, 'aab': z.away.values}).to_parquet(MV/f'matchs_{y}.parquet', index=False)
x = pd.read_parquet('/home/claude/lab/xg_v4/xg_final.parquet', columns=['season', 'game']); g6 = set(x[x.season == 2026].game)
FIN = str(s[s.gameId.isin(g6)].date.astype(str).max()); print('matchs_*.parquet ok ; date des donnees', FIN)
ID = {**dict(zip(s[s.season == 2026].home, s[s.season == 2026].home_id)), **dict(zip(s[s.season == 2026].away, s[s.season == 2026].away_id))}
OUT = HL/'donnees/nhl_stats/team_summary_2026.json'; TAG = OUT.with_suffix('.date')
if OUT.exists() and TAG.exists() and TAG.read_text() == FIN and not os.environ.get('FORCE'): print('classement deja la pour', FIN); raise SystemExit
for k in range(4):
    try:
        r = requests.get(f'https://api-web.nhle.com/v1/standings/{FIN}', timeout=15)
        if r.ok: break
    except Exception as e: print('reessai', e)
    time.sleep(2 * (k + 1))
else: raise SystemExit('API LNH injoignable : classement non mis a jour')
L = []
for t in r.json()['standings']:
    ab = t['teamAbbrev']['default']; assert ab in ID, ab
    L.append(dict(teamId=int(ID[ab]), teamAbbrev=ab, pointPct=t['pointPctg'], gamesPlayed=t['gamesPlayed'], wins=t['wins'], losses=t['losses'],
                  otLosses=t['otLosses'], points=t['points'], goalsFor=t['goalFor'], goalsAgainst=t['goalAgainst'], date=t['date']))
assert len(L) == 32, len(L); OUT.write_text(json.dumps(L, ensure_ascii=False)); TAG.write_text(FIN); print('classement', len(L), 'equipes au', FIN)
