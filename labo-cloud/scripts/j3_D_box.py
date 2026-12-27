# j3 (D_secondaires) : reconstruit les lignes match-par-match 2026-27 (format sk.pkl / tg.pkl / gl.pkl) a partir des
# fichiers deja telecharges lab/nhl_raw/2026/*.json.gz (pbp + presences). Raison : l'API stats (api.nhle.com/stats/rest)
# refuse maintenant les requetes par match ("Unsupported request"), et sk.pkl s'arrete au 25 nov. 2026.
# Ne modifie rien d'existant : sortie dans lab/jan3/D_secondaires/.
import gzip, json, glob, sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/scripts')
import lab_base as LB
O = '/home/claude/lab/jan3/D_secondaires/'
SC = LB.SC; COMP = LB.COMP

def sec(s):
    m, x = s.split(':'); return int(m) * 60 + int(x)

def side_state(code, home):
    """(patineurs ajustes de l'equipe, de l'adversaire) ; on retire l'attaquant supplementaire si le gardien est sorti."""
    ag, ask, hsk, hg = int(code[0]), int(code[1]), int(code[2]), int(code[3])
    a_adj = ask - (1 if ag == 0 and ask >= 4 else 0); h_adj = hsk - (1 if hg == 0 and hsk >= 4 else 0)
    return (h_adj, a_adj) if home else (a_adj, h_adj)

S, T, G = [], [], []
for f in sorted(glob.glob('/home/claude/lab/nhl_raw/2026/*.json.gz')):
    d = json.load(gzip.open(f)); p = d['pbp']
    if p.get('gameType') != 2 or p.get('gameState') not in ('OFF', 'FINAL'): continue
    gid = p['id']; date = p['gameDate']
    H, A = p['homeTeam'], p['awayTeam']; tid = {H['id']: (H['abbrev'], 1), A['id']: (A['abbrev'], 0)}
    pos = {r['playerId']: (r['positionCode'], r['teamId'], r['firstName']['default'] + ' ' + r['lastName']['default']) for r in p['rosterSpots']}
    plays = [x for x in p['plays'] if x['periodDescriptor']['number'] <= 4 and x.get('situationCode')]
    t_ = lambda x: (x['periodDescriptor']['number'] - 1) * 1200 + sec(x['timeInPeriod'])
    st = {pid: dict(g=0, a=0, ppp=0, shp=0, sog=0, hit=0, blk=0, att=0, en=0) for pid in pos}
    team_sog = {1: 0, 0: 0}; team_g = {1: 0, 0: 0}; gk = {}
    for x in plays:
        k = x['typeDescKey']; dt = x.get('details', {}); own = dt.get('eventOwnerTeamId')
        if own not in tid: continue
        home = tid[own][1]
        if k in ('goal', 'shot-on-goal', 'missed-shot', 'blocked-shot'):
            sh = dt.get('scoringPlayerId') or dt.get('shootingPlayerId')
            if k == 'blocked-shot':
                # eventOwnerTeamId = equipe qui bloque ; le tireur est de l'autre equipe
                b = dt.get('blockingPlayerId')
                if b in st: st[b]['blk'] += 1
                if sh in st: st[sh]['att'] += 1
                continue
            if sh in st: st[sh]['att'] += 1
            if k in ('goal', 'shot-on-goal'):
                if sh in st: st[sh]['sog'] += 1
                team_sog[home] += 1
                gin = dt.get('goalieInNetId')
                if gin: gk.setdefault(gin, dict(sa=0, ga=0, team=1 - home)); gk[gin]['sa'] += 1
            if k == 'goal':
                team_g[home] += 1
                if dt.get('goalieInNetId'): gk[dt['goalieInNetId']]['ga'] += 1
                me, op = side_state(x['situationCode'], home)
                pp, shd = me > op, me < op
                for who in (dt.get('scoringPlayerId'), dt.get('assist1PlayerId'), dt.get('assist2PlayerId')):
                    if who in st:
                        st[who]['ppp'] += pp; st[who]['shp'] += shd
                if sh in st:
                    st[sh]['g'] += 1; st[sh]['en'] += int(not dt.get('goalieInNetId'))
                for w in ('assist1PlayerId', 'assist2PlayerId'):
                    if dt.get(w) in st: st[dt[w]]['a'] += 1
        elif k == 'hit':
            h_ = dt.get('hittingPlayerId')
            if h_ in st: st[h_]['hit'] += 1
    # intervalles d'AN par equipe (etat de l'evenement suivant applique a l'intervalle precedent)
    end = max(t_(x) for x in plays) if plays else 3600
    times = [t_(x) for x in plays]; codes = [x['situationCode'] for x in plays]
    ppint = {1: [], 0: []}; ppo = {1: 0, 0: 0}; prev = {1: False, 0: False}
    for i in range(len(plays) - 1):
        a, b = times[i], times[i + 1]
        c = codes[i + 1]
        for hm in (1, 0):
            me, op = side_state(c, hm); on = me > op
            if on and b > a: ppint[hm].append((a, b))
            if on and not prev[hm]: ppo[hm] += 1
            prev[hm] = on
    tpp = {hm: sum(b - a for a, b in ppint[hm]) for hm in (1, 0)}
    toi = {}; pptoi = {}
    for s_ in d['shifts']:
        if s_.get('typeCode') != 517 or not s_.get('startTime') or not s_.get('endTime') or s_['period'] > 4: continue
        a = (s_['period'] - 1) * 1200 + sec(s_['startTime']); b = (s_['period'] - 1) * 1200 + sec(s_['endTime'])
        if b <= a: continue
        pid = s_['playerId']; toi[pid] = toi.get(pid, 0) + b - a
        hm = tid.get(s_['teamId'], (None, None))[1]
        if hm is None: continue
        pptoi[pid] = pptoi.get(pid, 0) + sum(max(0, min(b, y) - max(a, x)) for x, y in ppint[hm])
    lastp = p.get('gameOutcome', {}).get('lastPeriodType', 'REG')
    hs, as_ = H.get('score', team_g[1]), A.get('score', team_g[0])
    for hm, me, op in ((1, H, A), (0, A, H)):
        gf, ga = (hs, as_) if hm else (as_, hs)
        T.append(dict(season=2026, gameId=gid, date=date, team=me['abbrev'], opp=op['abbrev'], home=hm, gf=gf, ga=ga,
                      sf=float(team_sog[hm]), sa=float(team_sog[1 - hm]), tpp=float(tpp[hm]), ppo=ppo[hm],
                      wins=int(gf > ga), losses=int(gf < ga and lastp == 'REG'), otLosses=int(gf < ga and lastp != 'REG')))
    for pid, (pc, tm, nm) in pos.items():
        if pc == 'G' or pid not in toi: continue   # dresse mais sans presence : pas de ligne (comme l'API)
        ab, hm = tid[tm]; r = st[pid]
        S.append(dict(gameId=gid, gameDate=date, pid=pid, name=nm, team=ab, opp=(A if hm else H)['abbrev'], homeRoad='H' if hm else 'R',
                      positionCode=pc, g=r['g'], a=r['a'], ppp=r['ppp'], shp=r['shp'], sog=r['sog'], toi=float(toi[pid]),
                      hit=r['hit'], blk=r['blk'], att=float(r['att']), emptyNetGoals=r['en'], pptoi=pptoi.get(pid, 0),
                      ppTimeOnIcePctPerGame=(pptoi.get(pid, 0) / tpp[hm]) if tpp[hm] else 0.0))
    # gardiens : partant = premier gardien presence en 1re periode
    first = {}
    for s_ in d['shifts']:
        if s_.get('typeCode') == 517 and pos.get(s_['playerId'], ('',))[0] == 'G' and s_['period'] == 1 and s_.get('startTime') == '00:00':
            first[s_['playerId']] = 1
    for pid, v in gk.items():
        if pid not in pos: continue
        ab, hm = tid[pos[pid][1]]
        G.append(dict(gameId=gid, gameDate=date, gid=pid, team=ab, opp=(A if hm else H)['abbrev'], homeRoad='H' if hm else 'R',
                      gamesStarted=int(pid in first), goalsAgainst=v['ga'], saves=v['sa'] - v['ga'], shotsAgainst=v['sa'], season=2026, date=date))

s = pd.DataFrame(S); t = pd.DataFrame(T); gl = pd.DataFrame(G)
s['season'] = 2026; s['date'] = s.gameDate; s['home'] = (s.homeRoad == 'H').astype(int); s['grp'] = np.where(s.positionCode == 'D', 'D', 'F')
s['fp'] = sum(SC[c] * s[c] for c in COMP)
tg = LB.team_context(t)
s = s.merge(tg[['season', 'gameId', 'team', 'tpp', 'rest', 'b2b', 'three4', 'travel', 'tz', 'tzhome']], on=['season', 'gameId', 'team'], how='left')
opp = tg[['season', 'gameId', 'team', 'rest', 'b2b', 'c_ga', 'c_sa', 'c_n']].rename(columns={'team': 'opp', 'rest': 'orest', 'b2b': 'ob2b'})
s = s.merge(opp, on=['season', 'gameId', 'opp'], how='left').sort_values(['pid', 'date', 'gameId']).reset_index(drop=True)
s['ppsh'] = np.where(s.tpp > 0, s.pptoi / s.tpp, np.nan)
gb = s.groupby(['season', 'pid']); s['n'] = gb.cumcount()
for c in COMP + ['toi', 'pptoi', 'tpp', 'att']: s['c_' + c] = gb[c].cumsum() - s[c]
for c in ['toi', 'pptoi', 'tpp']: s['l3_' + c] = gb[c].transform(lambda x: x.shift(1).rolling(3, min_periods=3).sum())
s.to_pickle(O + 'sk26.pkl'); tg.to_pickle(O + 'tg26.pkl'); gl.to_pickle(O + 'gl26.pkl')
print('patineurs', len(s), 'matchs', s.gameId.nunique(), 'dernier', s.date.max())
# validation contre sk.pkl (matchs <= 25 nov.)
old = pd.read_pickle('/home/claude/lab/sk.pkl'); old = old[old.season == 2026]
m = old.merge(s, on=['gameId', 'pid'], suffixes=('_o', '_n'))
print('lignes appariees', len(m), 'sur', len(old), '| lignes nouvelles sans equivalent (matchs anciens)', (s.gameId <= old.gameId.max()).sum() - len(m))
for c in COMP + ['toi', 'pptoi', 'fp']:
    print(f'  {c:6s} exact {np.mean(np.isclose(m[c+"_o"], m[c+"_n"], atol=1 if c in ("toi","pptoi") else 1e-6)):.3f}  corr {np.corrcoef(m[c+"_o"], m[c+"_n"])[0,1]:.4f}  somme {m[c+"_o"].sum():.0f}/{m[c+"_n"].sum():.0f}')
ot = pd.read_pickle('/home/claude/lab/tg.pkl'); ot = ot[ot.season == 2026].merge(tg, on=['gameId', 'team'], suffixes=('_o', '_n'))
for c in ['gf', 'ga', 'sf', 'tpp', 'ppo', 'wins', 'otLosses']:
    print(f'  equipe {c:8s} corr {np.corrcoef(ot[c+"_o"], ot[c+"_n"])[0,1]:.4f} exact {np.mean(np.isclose(ot[c+"_o"], ot[c+"_n"], atol=5 if c=="tpp" else 0)):.3f} moy {ot[c+"_o"].mean():.2f}/{ot[c+"_n"].mean():.2f}')
