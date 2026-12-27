"""Journaux de matchs reconstruits (l'API « stats » refuse les requetes par match depuis dec. 2026).
Sources : boxscore api-web (nhl_box/) + play-by-play et presences (nhl_raw/).
Sortie : /home/claude/lab/raw/<kind>_<ep>_<saison>.json, MEMES champs que fetch_lab.py (lus par lab_base.py),
plus /home/claude/lab/shifts/<saison>/<id>.json (format fetch_shifts.py, lu par shifts_lib.py).
Definitions : PPP/SHP : force officielle des buts (nhl_landing, summary.scoring), sinon situationCode ; buts dans un filet desert depuis situationCode du play-by-play (gardien retire = patineur de plus, pas un AN) ;
temps en AN = secondes ou l'equipe a plus de patineurs que l'adversaire, les deux gardiens dans le filet (meme regle que shifts_lib.py) ;
ppOpportunities = nombre de passages a un AN selon situationCode (approximation). Donnee absente = None, jamais 0.
Usage : build_logs.py 2026 2025 ...   (refait toujours la saison demandee)"""
import json, gzip, os, sys, glob, numpy as np
from concurrent.futures import ProcessPoolExecutor
L = '/home/claude/lab/'
def sec(t):
    m, s = t.split(':'); return int(m) * 60 + int(s)
def strength(sc, own_home):
    """situationCode = gardien visiteur, patineurs visiteurs, patineurs locaux, gardien local -> 'pp' | 'sh' | 'ev' pour l'equipe."""
    if not sc or len(sc) != 4 or not sc.isdigit(): return 'ev', False
    ag, ask, hsk, hg = map(int, sc)
    own_g, own_s, opp_g, opp_s = (hg, hsk, ag, ask) if own_home else (ag, ask, hg, hsk)
    oe = own_s - (own_g == 0); pe = opp_s - (opp_g == 0); empty = opp_g == 0
    if min(own_s, opp_s) < 3: return 'ev', empty      # tir de penalite
    return ('pp' if oe > pe else 'sh' if oe < pe else 'ev'), empty
def pp_seconds(shifts, goalies, teams):
    """temps en AN par joueur et par equipe, a partir des presences (meme logique que shifts_lib.game)."""
    d = [x for x in shifts if x.get('typeCode', 517) == 517 and x['period'] <= 4 and x.get('startTime') and x.get('endTime')]
    if not d or len({x['teamAbbrev'] for x in d}) < 2: return None
    Ln = max((x['period'] - 1) * 1200 + sec(x['endTime']) for x in d) + 1
    pl = {t: sorted({x['playerId'] for x in d if x['teamAbbrev'] == t}) for t in teams}
    ix = {t: {p: i for i, p in enumerate(pl[t])} for t in teams}; M = {t: np.zeros((Ln, len(pl[t])), bool) for t in teams}
    for x in d:
        t = x['teamAbbrev']
        if t not in M: continue
        a = (x['period'] - 1) * 1200 + sec(x['startTime']); b = (x['period'] - 1) * 1200 + sec(x['endTime'])
        if b > a: M[t][a:b, ix[t][x['playerId']]] = True
    sk = {t: M[t][:, [i for p, i in ix[t].items() if p not in goalies]].sum(1) for t in teams}
    gg = {t: M[t][:, [i for p, i in ix[t].items() if p in goalies]].sum(1) for t in teams}
    out = {}
    for t in teams:
        o = [u for u in teams if u != t][0]
        pp = (sk[t] > sk[o]) & (gg[t] == 1) & (gg[o] == 1) & (sk[o] >= 3)
        A = M[t][pp].sum(0); out[t] = (int(pp.sum()), {p: int(A[i]) for p, i in ix[t].items()})
    return out
def one(fb):
    s = fb.split('/')[-2]; g = int(fb.split('/')[-1][:10])
    b = json.load(gzip.open(fb)); fr = f'{L}nhl_raw/{s}/{g}.json.gz'
    d = json.load(gzip.open(fr)) if os.path.exists(fr) else None
    pbp = d['pbp'] if d else {}; shifts = d['shifts'] if d else []
    date = b.get('gameDate'); H, A = b['homeTeam'], b['awayTeam']; ab = {H['id']: H['abbrev'], A['id']: A['abbrev']}
    full = {r['playerId']: f"{r['firstName']['default']} {r['lastName']['default']}" for r in pbp.get('rosterSpots', [])}
    lpt = (b.get('gameOutcome') or {}).get('lastPeriodType')
    PG = b.get('playerByGameStats', {}); team_of = {}; goalies = set()
    for side in ('homeTeam', 'awayTeam'):
        for grp in ('forwards', 'defense', 'goalies'):
            for p in PG.get(side, {}).get(grp, []):
                team_of[p['playerId']] = b[side]['abbrev']
                if grp == 'goalies': goalies.add(p['playerId'])
    # --- play-by-play : points en AN / DN, filets deserts, tentatives, opportunites d'AN
    ppp, shp, eng, att, ppg_team = {}, {}, {}, {}, {}; ppo = {H['abbrev']: 0, A['abbrev']: 0}; prev = {H['abbrev']: False, A['abbrev']: False}
    have_pbp = bool(pbp.get('plays'))
    # force officielle de chaque but (landing) si disponible : prioritaire sur situationCode
    LST = {}; n_land = 0; fl = f'{L}nhl_landing/{s}/{g}.json.gz'
    if os.path.exists(fl):
        for per in json.load(gzip.open(fl)).get('scoring', []):
            for x in per.get('goals', []):
                if x.get('strength') in ('pp', 'sh', 'ev'):
                    LST[((per.get('periodDescriptor') or {}).get('number'), x.get('timeInPeriod'), x.get('playerId'))] = x['strength']
    for p in pbp.get('plays', []):
        if (p.get('periodDescriptor') or {}).get('periodType') == 'SO': continue
        sc = p.get('situationCode'); de = p.get('details') or {}; k = p.get('typeDescKey')
        for t, home in ((H['abbrev'], True), (A['abbrev'], False)):
            st, _ = strength(sc, home); on = st == 'pp'
            if on and not prev[t]: ppo[t] += 1
            prev[t] = on
        if k in ('shot-on-goal', 'missed-shot', 'blocked-shot', 'goal'):
            sh = de.get('scoringPlayerId') if k == 'goal' else de.get('shootingPlayerId')
            if sh: att[sh] = att.get(sh, 0) + 1
        if k == 'goal':
            t = ab.get(de.get('eventOwnerTeamId')) or team_of.get(de.get('scoringPlayerId'))
            st, empty = strength(sc, t == H['abbrev'])
            key = ((p.get('periodDescriptor') or {}).get('number'), p.get('timeInPeriod'), de.get('scoringPlayerId'))
            if key in LST: st = LST[key]; n_land += 1
            if empty and de.get('scoringPlayerId'): eng[de['scoringPlayerId']] = eng.get(de['scoringPlayerId'], 0) + 1
            if st == 'pp': ppg_team[t] = ppg_team.get(t, 0) + 1
            for r in ('scoringPlayerId', 'assist1PlayerId', 'assist2PlayerId'):
                q = de.get(r)
                if not q: continue
                if st == 'pp': ppp[q] = ppp.get(q, 0) + 1
                if st == 'sh': shp[q] = shp.get(q, 0) + 1
    PPS = pp_seconds(shifts, goalies, [H['abbrev'], A['abbrev']]) if shifts else None
    R = {k: [] for k in ('skater_summary', 'skater_realtime', 'skater_powerplay', 'goalie_summary', 'team_summary', 'team_powerplay')}
    for side, opp, hr in (('homeTeam', 'awayTeam', 'H'), ('awayTeam', 'homeTeam', 'R')):
        me, ot = b[side], b[opp]; t = me['abbrev']; o = ot['abbrev']
        tpp = PPS[t][0] if PPS else None; ppl = PPS[t][1] if PPS else {}
        for grp in ('forwards', 'defense'):
            for p in PG.get(side, {}).get(grp, []):
                q = p['playerId']; toi = sec(p['toi']) if p.get('toi') else None
                pv = lambda dct: (dct.get(q, 0) if have_pbp else None)
                R['skater_summary'].append(dict(gameId=g, gameDate=date, playerId=q, skaterFullName=full.get(q, p['name']['default']), teamAbbrev=t,
                    opponentTeamAbbrev=o, homeRoad=hr, positionCode=p.get('position'), goals=p.get('goals'), assists=p.get('assists'),
                    ppPoints=pv(ppp), shPoints=pv(shp), shots=p.get('sog', p.get('shots')), timeOnIcePerGame=toi,
                    powerPlayGoals_box=p.get('powerPlayGoals'), pim=p.get('pim'), plusMinus=p.get('plusMinus')))
                R['skater_realtime'].append(dict(gameId=g, playerId=q, hits=p.get('hits'), blockedShots=p.get('blockedShots'),
                    totalShotAttempts=pv(att), emptyNetGoals=pv(eng), giveaways=p.get('giveaways'), takeaways=p.get('takeaways')))
                pt = ppl.get(q, 0) if PPS else None
                R['skater_powerplay'].append(dict(gameId=g, playerId=q, ppTimeOnIce=pt,
                    ppTimeOnIcePctPerGame=(pt / tpp if PPS and tpp else None)))
        gls = PG.get(side, {}).get('goalies', []); dk = any('decision' in x for sd in ('homeTeam', 'awayTeam') for x in PG.get(sd, {}).get('goalies', [])); played = [x for x in gls if x.get('toi') and sec(x['toi']) > 0]
        won = (me.get('score') or 0) > (ot.get('score') or 0)
        for p in gls:
            q = p['playerId']; ga = p.get('goalsAgainst'); dec = p.get('decision')
            R['goalie_summary'].append(dict(gameId=g, gameDate=date, playerId=q, goalieFullName=full.get(q, p['name']['default']), teamAbbrev=t,
                opponentTeamAbbrev=o, homeRoad=hr, gamesStarted=(1 if p.get('starter') else 0) if 'starter' in p else None,
                goalsAgainst=ga, saves=p.get('saves'), shotsAgainst=p.get('shotsAgainst'),
                shutouts=int(won and ga == 0 and len(played) == 1 and p in played),
                wins=int(dec == 'W') if dk else None, losses=int(dec == 'L') if dk else None,
                otLosses=int(dec == 'O') if dk else None, timeOnIce=sec(p['toi']) if p.get('toi') else None))
        gf, ga = me.get('score'), ot.get('score')
        R['team_summary'].append(dict(gameId=g, gameDate=date, teamId=me['id'], teamFullName=f"{me.get('placeName', {}).get('default', '')} {me.get('commonName', {}).get('default', '')}".strip(),
            homeRoad=hr, opponentTeamAbbrev=o, goalsFor=gf, goalsAgainst=ga, shotsForPerGame=me.get('sog'), shotsAgainstPerGame=ot.get('sog'),
            wins=int(gf > ga), losses=int(gf < ga and lpt == 'REG'), otLosses=int(gf < ga and lpt in ('OT', 'SO')), lastPeriodType=lpt, teamAbbrev=t))
        R['team_powerplay'].append(dict(gameId=g, teamId=me['id'], ppTimeOnIcePerGame=tpp, ppOpportunities=ppo[t] if have_pbp else None,
            powerPlayGoalsFor=ppg_team.get(t, 0) if have_pbp else None))
    # presences au format fetch_shifts.py
    if shifts:
        os.makedirs(f'{L}shifts/{s}', exist_ok=True)
        json.dump([[x['playerId'], x['teamAbbrev'], x['period'], x['startTime'], x['endTime'], x.get('typeCode', 517)] for x in shifts], open(f'{L}shifts/{s}/{g}.json', 'w'))
    return R, bool(d), PPS is not None, bool(LST)
if __name__ == '__main__':
    os.makedirs(L + 'raw', exist_ok=True)
    for y in map(int, sys.argv[1:]):
        fs = sorted(glob.glob(f'{L}nhl_box/{y}/*.json.gz'))
        with ProcessPoolExecutor(2) as ex: res = list(ex.map(one, fs, chunksize=20))
        for k in res[0][0]:
            json.dump([r for R, *_ in res for r in R[k]], open(f'{L}raw/{k}_{y}{y + 1}.json', 'w'))
        print(y, 'matchs', len(fs), 'avec pbp', sum(r[1] for r in res), 'avec temps en AN', sum(r[2] for r in res), 'avec force officielle des buts', sum(r[3] for r in res), flush=True)
