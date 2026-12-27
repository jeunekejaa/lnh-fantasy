# Buts a forces egales et sur-la-glace par joueur-match, refait depuis le brut LNH (pbp + presences), SANS l'artefact de frontiere :
# un joueur est sur la glace pour un but a t si debut < t <= fin de presence (celui qui sort au but compte, celui qui entre non).
# Forces egales = meme nombre total de joueurs (patineurs + gardien) de chaque cote (situationCode) -> 5c5, 4c4, 3c3, et 6c5 gardien retire.
import gzip, json, glob, sys, pandas as pd
L = '/home/claude/lab/'; OUT = L + 'kodo_idees/05_chance_normes/'
def sec(t): a, b = t.split(':'); return int(a) * 60 + int(b)
def one(f):
    try: d = json.load(gzip.open(f))
    except Exception: return []
    p = d['pbp']
    if p.get('gameType') != 2: return []
    gid = p['id']; hid = p['homeTeam']['id']
    sh = d['shifts']; sh = sh['data'] if isinstance(sh, dict) else sh
    sh = [s for s in sh if s.get('typeCode') == 517 and s.get('startTime') and s.get('endTime')]
    if not sh: return []
    gks = {r['playerId'] for r in p.get('rosterSpots', []) if r.get('positionCode') == 'G'}
    SH = [(s['playerId'], s['teamId'], s['period'], sec(s['startTime']), sec(s['endTime'])) for s in sh if s['playerId'] not in gks]
    out = []
    for e in p['plays']:
        if e['typeDescKey'] != 'goal': continue
        pr = e['periodDescriptor']['number']
        if pr >= 5: continue
        x = e.get('details') or {}; sc = e.get('situationCode') or ''
        if len(sc) != 4: continue
        ag, as_, hs, hg = (int(c) for c in sc); es = int(ag + as_ == hs + hg)
        t = sec(e['timeInPeriod']); tm = x.get('eventOwnerTeamId')
        on = {q for q, tq, pp, a, b in SH if pp == pr and tq == tm and a < t <= b}
        if t == 0: on = {q for q, tq, pp, a, b in SH if pp == pr and tq == tm and a == 0}
        scorers = [x.get('scoringPlayerId'), x.get('assist1PlayerId'), x.get('assist2PlayerId')]
        for q in on: out.append((gid, q, es, 1, int(q in scorers)))
        for q in scorers:   # point marque sans apparaitre sur la glace (trou de presences) : on le garde, note on=0
            if q and q not in on: out.append((gid, q, es, 0, 1))
    return out
if __name__ == '__main__':
    for y in [int(a) for a in sys.argv[1:]]:
        R = [r for f in sorted(glob.glob(L + f'nhl_raw/{y}/*.json.gz')) for r in one(f)]
        D = pd.DataFrame(R, columns=['gameId', 'pid', 'es', 'on', 'pt'])
        A = D.groupby(['pid', 'gameId']).apply(lambda g: pd.Series({'gf_all': g.on.sum(), 'gf_es': (g.on * g.es).sum(), 'pt_all': g.pt.sum(), 'pt_es': (g.pt * g.es).sum(), 'pt_off': ((1 - g.on) * g.pt).sum()})).reset_index()
        A['season'] = y; A.to_pickle(OUT + f'esgf_{y}.pkl')
        print(y, 'buts', D[D.on == 1].groupby('gameId').size().sum(), 'pts hors glace', int(A.pt_off.sum()), 'sur', int(A.pt_all.sum()), '| IPP AF', round(A.pt_es.sum() / A.gf_es.sum(), 3), flush=True)
