"""Petites donnees FACTICES pour tester la chaine sans les vraies donnees. Usage : LAB=/tmp/fakelab python3 make_fake.py
Cree sk.pkl, tg.pkl, gl.pkl, careers.json, pre_players.csv, xg_v4/player_games.pkl, xg_mp/player_games.pkl (structures identiques aux vraies, valeurs aleatoires)."""
import os, json, numpy as np, pandas as pd
L = os.environ['LAB']; assert 'fake' in L, 'LAB doit pointer vers un dossier factice'; os.makedirs(L + '/xg_v4', exist_ok=True); os.makedirs(L + '/xg_mp', exist_ok=True)
rng = np.random.default_rng(1); TEAMS = ['MTL', 'TOR', 'BOS', 'NYR', 'EDM', 'CGY', 'VAN', 'COL']; NG = 40
pl = {}; nid = 8470000
def new(team, pos):
    global nid; nid += 1; pl[nid] = dict(team=team, pos=pos, tal=rng.gamma(2, .35) * (0.6 if pos == 'D' else 1), phys=rng.gamma(2, .5), dur=rng.uniform(.75, 1), b=f'{rng.integers(1985,2004)}-{rng.integers(1,13):02d}-15'); return nid
roster = {t: [new(t, 'F') for _ in range(12)] + [new(t, 'D') for _ in range(6)] for t in TEAMS}
goalies = {t: [new(t, 'G'), new(t, 'G')] for t in TEAMS}
SK, TG, GL, XG = [], [], [], []
for y in range(2010, 2027):
    ng = 16 if y == 2026 else NG
    for t in TEAMS:                                           # roulement : 2 nouveaux joueurs par equipe et par saison, echanges
        for _ in range(2):
            i = rng.integers(0, 18); old = roster[t][i]; roster[t][i] = new(t, pl[old]['pos'])
        if rng.random() < .3:
            u = TEAMS[rng.integers(0, 8)]; i, j = rng.integers(0, 12, 2); roster[t][i], roster[u][j] = roster[u][j], roster[t][i]
    sched = [(TEAMS[a], TEAMS[b]) for r in range(ng) for a, b in [tuple(rng.permutation(8)[:2])] for _ in [0]]
    games = []
    for d in range(ng * 4):
        perm = rng.permutation(8); games += [(d, TEAMS[perm[2 * i]], TEAMS[perm[2 * i + 1]]) for i in range(4)]
    games = [g for g in games if True][: ng * 4]
    for gi, (d, h, a) in enumerate(games, 1):
        gid = y * 1000000 + 20000 + gi; date = (pd.Timestamp(f'{y}-10-05') + pd.Timedelta(days=int(d))).strftime('%Y-%m-%d')
        gf = {}
        for t, o, hm in ((h, a, 1), (a, h, 0)):
            G = 0; rows = []
            for p in roster[t]:
                q = pl[p]
                if rng.random() > q['dur']: continue
                toi = rng.normal(1200 if q['pos'] == 'D' else 900, 120) * (0.7 + q['tal'] / 2)
                ixg = q['tal'] * .25 * toi / 1000; g = rng.poisson(ixg); a_ = rng.poisson(q['tal'] * .35); sog = rng.poisson(1 + q['tal'] * 2.5)
                r = dict(pid=p, season=y, gameId=gid, gameDate=date, date=date, team=t, opp=o, home=hm, name=f'Joueur {p}', positionCode='D' if q['pos'] == 'D' else 'C', grp=q['pos'],
                         g=g, a=a_, ppp=min(g + a_, rng.poisson(.15 + q['tal'] * .2)), shp=int(rng.random() < .01), sog=max(sog, g), hit=rng.poisson(q['phys']), blk=rng.poisson(q['phys'] * (1.5 if q['pos'] == 'D' else .6)),
                         toi=max(int(toi), 60), pptoi=int(rng.uniform(0, 200) * q['tal']), att=sog + rng.poisson(2))
                rows.append(r); G += g; XG.append(dict(pid=p, season=y, gameId=gid, ixg_true=ixg))
            for r in rows: r['ongf'] = min(G, r['g'] + r['a'] + rng.poisson(.3))
            SK += rows; gf[t] = G
        sa = {h: rng.poisson(30), a: rng.poisson(30)}
        for t, o, hm in ((h, a, 1), (a, h, 0)):
            w = int(gf[t] > gf[o] or (gf[t] == gf[o] and hm == 1)); otl = int(gf[t] == gf[o] and hm == 0)
            TG.append(dict(season=y, gameId=gid, date=date, team=t, opp=o, home=hm, gf=gf[t], ga=gf[o], sf=sa[o], sa=sa[t], tpp=300, ppo=3, wins=w, losses=1 - w - otl, otLosses=otl))
            gk = goalies[t][0 if rng.random() < .65 else 1]; ga = gf[o]
            GL.append(dict(gid=gk, goalieFullName=f'Gardien {gk}', team=t, opp=o, gameId=gid, gameDate=date, date=date, season=y, gamesStarted=1, goalsAgainst=ga, saves=sa[t] - ga, shotsAgainst=sa[t], shutouts=int(ga == 0), wins=w, losses=1 - w - otl, otLosses=otl, timeOnIce=3600))
sk = pd.DataFrame(SK); SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); sk['fp'] = sum(SC[c] * sk[c] for c in SC)
tg = pd.DataFrame(TG); sk = sk.merge(tg[['season', 'gameId', 'team', 'tpp']], on=['season', 'gameId', 'team'], how='left'); sk['ppsh'] = sk.pptoi / sk.tpp
sk.to_pickle(L + '/sk.pkl'); tg.to_pickle(L + '/tg.pkl'); pd.DataFrame(GL).to_pickle(L + '/gl.pkl')
car = {}
for p, q in pl.items():
    if q['pos'] == 'G': continue
    x = sk[sk.pid == p].groupby('season').agg(gp=('g', 'size'), g=('g', 'sum'), a=('a', 'sum')).reset_index()
    st = [[f'{s}{s+1}', 'NHL', 2, int(r.gp), int(r.g), int(r.a)] for s, r in zip(x.season, x.itertuples())]
    if len(x): s0 = int(x.season.min()); st.append([f'{s0-1}{s0}', 'AHL', 2, 60, int(rng.poisson(15)), int(rng.poisson(20))])
    car[str(p)] = dict(st=st, b=q['b'], pick=int(rng.integers(1, 200)), dy=int(q['b'][:4]) + 18, h=int(rng.integers(175, 200)), w=int(rng.integers(80, 105)))
json.dump(car, open(L + '/careers.json', 'w'))
pre = sk.groupby(['season', 'pid']).head(3)[['season', 'pid', 'toi', 'g', 'a', 'sog']].rename(columns={'season': 'y'}); pre['gameId'] = 0; pre.to_csv(L + '/pre_players.csv', index=False)
X = pd.DataFrame(XG).merge(sk[['pid', 'gameId', 'g', 'a', 'ongf', 'team', 'toi']], on=['pid', 'gameId'])
for src, noise in (('xg_v4', .02), ('xg_mp', .04)):
    T = pd.DataFrame({'pid': X.pid, 'season': X.season, 'gameId': X.gameId, 'teamId': X.team, 'ixg': (X.ixg_true + rng.normal(0, noise, len(X))).clip(0), 'ishots': 2, 'igoals': X.g,
                      'a1': (X.a + 1) // 2, 'a2': X.a // 2, 'ongf': X.ongf, 'onga': rng.poisson(.7, len(X)), 'onxgf': X.ongf * .9 + rng.normal(0, .1, len(X)).clip(0), 'onxga': .7, 'toi': X.toi})
    T.loc[T.sample(frac=.01, random_state=0).index, ['ongf', 'onxgf']] = np.nan        # quelques matchs sans presences
    T.to_pickle(L + f'/{src}/player_games.pkl')
print('factice :', len(sk), 'patineurs-matchs,', len(tg), 'equipes-matchs,', len(GL), 'departs,', len(car), 'carrieres')
