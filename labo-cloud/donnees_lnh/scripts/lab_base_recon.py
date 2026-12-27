"""[Copie reconstruction 26 dec. 2026 : temps en AN absent = NaN (pas 0) ; tg garde lpt = REG/OT/SO.]
Labo : jeu de données match par match (patineurs), avec seulement l'information connue AVANT chaque match.
Produit /home/claude/lab/sk.pkl et /home/claude/lab/tg.pkl.
"""
import json, numpy as np, pandas as pd, math

RAW = '/home/claude/lab/raw'
SEASONS = list(range(2010, 2027))   # 2015 = 2015-16 … 2025 = 2025-26
SC = dict(g=3, a=2, ppp=0.5, shp=0.5, sog=0.2, hit=0.2, blk=0.4)
COMP = list(SC)

# coordonnées approximatives des arénas (déplacements) et fuseau horaire (heures vs UTC, hiver)
ARENA = {'ANA': (33.81, -117.88, -8), 'ARI': (33.53, -112.26, -7), 'UTA': (40.77, -111.90, -7), 'BOS': (42.37, -71.06, -5),
         'BUF': (42.88, -78.88, -5), 'CGY': (51.04, -114.05, -7), 'CAR': (35.80, -78.72, -5), 'CHI': (41.88, -87.67, -6),
         'COL': (39.75, -105.01, -7), 'CBJ': (39.97, -83.01, -5), 'DAL': (32.79, -96.81, -6), 'DET': (42.34, -83.06, -5),
         'EDM': (53.55, -113.50, -7), 'FLA': (26.16, -80.33, -5), 'LAK': (34.04, -118.27, -8), 'MIN': (44.94, -93.10, -6),
         'MTL': (45.50, -73.57, -5), 'NSH': (36.16, -86.78, -6), 'NJD': (40.73, -74.17, -5), 'NYI': (40.72, -73.73, -5),
         'NYR': (40.75, -73.99, -5), 'OTT': (45.30, -75.93, -5), 'PHI': (39.90, -75.17, -5), 'PIT': (40.44, -79.99, -5),
         'SJS': (37.33, -121.90, -8), 'SEA': (47.62, -122.35, -8), 'STL': (38.63, -90.20, -6), 'TBL': (27.94, -82.45, -5),
         'TOR': (43.64, -79.38, -5), 'VAN': (49.28, -123.11, -8), 'VGK': (36.10, -115.18, -8), 'WSH': (38.90, -77.02, -5),
         'WPG': (49.89, -97.14, -6)}


def km(a, b):
    if a not in ARENA or b not in ARENA: return np.nan
    la1, lo1, _ = ARENA[a]; la2, lo2, _ = ARENA[b]
    p = math.pi / 180; d = 0.5 - math.cos((la2 - la1) * p) / 2 + math.cos(la1 * p) * math.cos(la2 * p) * (1 - math.cos((lo2 - lo1) * p)) / 2
    return 12742 * math.asin(math.sqrt(d))


def load(kind, ep, y):
    return pd.DataFrame(json.load(open(f'{RAW}/{kind}_{ep}_{y}{y + 1}.json')))


def season_frames(y):
    s = load('skater', 'summary', y).merge(load('skater', 'realtime', y), on=['gameId', 'playerId'], how='left') \
        .merge(load('skater', 'powerplay', y), on=['gameId', 'playerId'], how='left')
    s = s.rename(columns={'playerId': 'pid', 'skaterFullName': 'name', 'teamAbbrev': 'team', 'opponentTeamAbbrev': 'opp',
                          'goals': 'g', 'assists': 'a', 'ppPoints': 'ppp', 'shPoints': 'shp', 'shots': 'sog', 'hits': 'hit',
                          'blockedShots': 'blk', 'timeOnIcePerGame': 'toi', 'ppTimeOnIce': 'pptoi', 'totalShotAttempts': 'att'})
    s['season'] = y; s['date'] = s['gameDate']; s['home'] = (s['homeRoad'] == 'H').astype(int)
    s['grp'] = np.where(s['positionCode'] == 'D', 'D', 'F')
    for c in COMP + ['toi', 'att']: s[c] = pd.to_numeric(s[c], errors='coerce').fillna(0)
    s['pptoi'] = pd.to_numeric(s['pptoi'], errors='coerce')   # presences absentes -> NaN
    s['fp'] = sum(SC[c] * s[c] for c in COMP)
    # équipes : abréviation via les matchs (une ligne d'équipe donne l'adversaire ; l'autre abréviation du match est la sienne)
    gm = s.groupby('gameId')['team'].agg(lambda x: sorted(set(x)))
    t = load('team', 'summary', y).merge(load('team', 'powerplay', y)[['gameId', 'teamId', 'ppTimeOnIcePerGame', 'ppOpportunities']], on=['gameId', 'teamId'], how='left')
    t['team'] = [next((a for a in gm.get(g, []) if a != o), None) for g, o in zip(t['gameId'], t['opponentTeamAbbrev'])]
    t = t.rename(columns={'opponentTeamAbbrev': 'opp', 'goalsFor': 'gf', 'goalsAgainst': 'ga', 'shotsForPerGame': 'sf',
                          'shotsAgainstPerGame': 'sa', 'ppTimeOnIcePerGame': 'tpp', 'ppOpportunities': 'ppo'})
    t['season'] = y; t['date'] = t['gameDate']; t['home'] = (t['homeRoad'] == 'H').astype(int)
    t = t.rename(columns={'lastPeriodType': 'lpt'})
    t = t[['season', 'gameId', 'date', 'team', 'opp', 'home', 'gf', 'ga', 'sf', 'sa', 'tpp', 'ppo', 'wins', 'losses', 'otLosses', 'lpt']]
    gl = load('goalie', 'summary', y).rename(columns={'playerId': 'gid', 'teamAbbrev': 'team', 'opponentTeamAbbrev': 'opp'})
    gl['season'] = y; gl['date'] = gl['gameDate']
    return s, t, gl


def team_context(t):
    """Avant chaque match d'une équipe : jours de repos, 2e soir, 3 en 4, km depuis le dernier match, fuseaux, cumul GF/GA/SF/SA."""
    t = t.sort_values(['team', 'date']).copy()
    t['venue'] = np.where(t['home'] == 1, t['team'], t['opp'])
    d = pd.to_datetime(t['date'])
    t['rest'] = d.groupby(t['team']).diff().dt.days
    t['b2b'] = (t['rest'] == 1).astype(int)
    prev2 = d.groupby(t['team']).shift(2)
    t['three4'] = ((d - prev2).dt.days <= 3).astype(int)
    pv = t.groupby('team')['venue'].shift(1)
    t['travel'] = [km(a, b) if isinstance(a, str) else np.nan for a, b in zip(pv, t['venue'])]
    tzv = t['venue'].map(lambda v: ARENA.get(v, (0, 0, np.nan))[2]); tzp = pv.map(lambda v: ARENA.get(v, (0, 0, np.nan))[2] if isinstance(v, str) else np.nan)
    t['tz'] = tzv - tzp                      # + = vers l'est
    t['tzhome'] = tzv - t['team'].map(lambda v: ARENA.get(v, (0, 0, np.nan))[2])   # écart avec son fuseau habituel
    for c in ['gf', 'ga', 'sf', 'sa', 'tpp']:
        t['c_' + c] = t.groupby('team')[c].cumsum() - t[c]
    t['c_n'] = t.groupby('team').cumcount()
    return t


def build():
    S, T, G = [], [], []
    for y in SEASONS:
        s, t, g = season_frames(y); S.append(s); T.append(team_context(t)); G.append(g)
    sk = pd.concat(S, ignore_index=True); tg = pd.concat(T, ignore_index=True); gl = pd.concat(G, ignore_index=True)
    sk = sk.merge(tg[['season', 'gameId', 'team', 'tpp', 'rest', 'b2b', 'three4', 'travel', 'tz', 'tzhome']], on=['season', 'gameId', 'team'], how='left')
    opp = tg[['season', 'gameId', 'team', 'rest', 'b2b', 'c_ga', 'c_sa', 'c_n']].rename(columns={'team': 'opp', 'rest': 'orest', 'b2b': 'ob2b'})
    sk = sk.merge(opp, on=['season', 'gameId', 'opp'], how='left')
    sk = sk.sort_values(['pid', 'date', 'gameId']).reset_index(drop=True)
    sk['ppsh'] = np.where(sk['tpp'] > 0, sk['pptoi'] / sk['tpp'], np.nan)
    # cumul de la saison AVANT le match
    gb = sk.groupby(['season', 'pid'])
    sk['n'] = gb.cumcount()
    for c in COMP + ['toi', 'pptoi', 'tpp', 'att']:
        sk['c_' + c] = gb[c].cumsum() - sk[c]
    # 3 derniers matchs (temps de jeu, part de l'AN)
    for c in ['toi', 'pptoi', 'tpp']:
        sk['l3_' + c] = gb[c].transform(lambda x: x.shift(1).rolling(3, min_periods=3).sum())
    sk.to_pickle('/home/claude/lab/sk.pkl'); tg.to_pickle('/home/claude/lab/tg.pkl'); gl.to_pickle('/home/claude/lab/gl.pkl')
    print('patineurs', len(sk), 'équipes-matchs', len(tg), 'gardiens', len(gl))


if __name__ == '__main__':
    build()
