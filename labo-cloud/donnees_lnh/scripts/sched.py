"""Calendrier LNH 2010-11 -> aujourd'hui depuis api-web (/v1/schedule/<date>, semaine par semaine).
Sortie : /home/claude/lab/schedule.pkl (une ligne par match : gameId, season, gameType, date, home, away, scores, etat, lastPeriodType).
L'API « stats » refuse maintenant les requetes par saison/date : c'est l'equivalent qui marche."""
import json, time, urllib.request, datetime as dt, pandas as pd
from concurrent.futures import ThreadPoolExecutor
def get(u, tries=5):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40) as r: return json.load(r)
        except Exception:
            time.sleep(2 * (k + 1))
    return {}
days = []; d = dt.date(2010, 9, 1)
while d <= dt.date.today(): days.append(d); d += dt.timedelta(days=7)
def wk(d):
    J = get(f'https://api-web.nhle.com/v1/schedule/{d.isoformat()}'); out = []
    for day in J.get('gameWeek', []):
        for g in day.get('games', []):
            out.append(dict(gameId=g['id'], season=int(str(g['season'])[:4]), gameType=g['gameType'], date=day['date'],
                            startTimeUTC=g.get('startTimeUTC'), home=g['homeTeam']['abbrev'], away=g['awayTeam']['abbrev'],
                            home_id=g['homeTeam']['id'], away_id=g['awayTeam']['id'],
                            home_score=g['homeTeam'].get('score'), away_score=g['awayTeam'].get('score'),
                            state=g.get('gameState'), sched_state=g.get('gameScheduleState'), neutral=g.get('neutralSite'),
                            lastPeriodType=(g.get('gameOutcome') or {}).get('lastPeriodType')))
    return out, bool(J)
with ThreadPoolExecutor(8) as ex: R = list(ex.map(wk, days))
print('semaines sans reponse :', sum(1 for _, ok in R if not ok))
S = pd.DataFrame([r for rr, _ in R for r in rr]).drop_duplicates('gameId', keep='last').sort_values('gameId').reset_index(drop=True)
S.to_pickle('/home/claude/lab/schedule.pkl')
print(S.groupby(['season', 'gameType']).size().unstack())
print(S[(S.season == 2026)].state.value_counts())
