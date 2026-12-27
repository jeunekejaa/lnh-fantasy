# j3 : verifie les presences (ancien stints_build vs j3_stints_build_v2) contre lab/xg_maison/player_games.pkl (ongf/onga).
# Comparaison juste : matchs dont TOUS les buts sont en temps reglementaire et sans filet desert (les presences s'arretent a 60:00
# et le xG simple exclut le filet desert ; player_games compte tout). Usage : python3 scripts/j3_stints_verify.py 2022
import gzip, json, glob, sys, collections, numpy as np, pandas as pd
L = '/home/claude/lab/'; y = int(sys.argv[1]) if len(sys.argv) > 1 else 2022
OLD = L + f'kodo12/stints_{y}.pkl'; NEW = L + f'jan3/E_audit/stints_v2_{y}.pkl'
def sec(t): a, b = t.split(':'); return int(a) * 60 + int(b)
clean = set(); pbp_str = collections.Counter(); hometeam = {}
for f in sorted(glob.glob(L + f'nhl_raw/{y}/*.json.gz')):
    try: p = json.load(gzip.open(f))['pbp']
    except Exception: continue
    if p.get('gameType') != 2: continue
    gid = p['id']; hid = p['homeTeam']['id']; ok = True
    for e in p['plays']:
        if e['typeDescKey'] != 'goal': continue
        pr = e['periodDescriptor']['number']; c = str(e.get('situationCode', '')); own = (e.get('details') or {}).get('eventOwnerTeamId')
        if pr > 3 or len(c) != 4: ok = False; continue
        ag, ask, hsk, hg = map(int, c); home = own == hid
        if (hg if not home else ag) == 0: ok = False; continue   # filet desert
        my, op = (hsk, ask) if home else (ask, hsk)
        if ag == 1 and hg == 1: pbp_str['5c5' if my == op == 5 else ('AN' if my > op else ('DN' if my < op else 'egal autre'))] += 1
        else: pbp_str['gardien retire'] += 1
    if ok: clean.add(gid)
PG = pd.read_pickle(L + 'xg_maison/player_games.pkl'); PG = PG[PG.season == y][['pid', 'gameId', 'ongf', 'onga']]
def onice(D):
    r = []
    for g, hp, ap, gh, ga in zip(D.gameId.values, D.hp.values, D.ap.values, D.gh.values, D.ga.values):
        if gh == 0 and ga == 0: continue
        for q in hp: r.append((g, q, gh, ga))
        for q in ap: r.append((g, q, ga, gh))
    X = pd.DataFrame(r, columns=['gameId', 'pid', 'gf', 'gaa']).groupby(['gameId', 'pid']).sum().reset_index(); return X
def strength(D):
    n = D.hp.map(len).values, D.ap.map(len).values; c = collections.Counter()
    for nh, na, gh, ga in zip(n[0], n[1], D.gh.values, D.ga.values):
        for k, my, op in ((gh, nh, na), (ga, na, nh)):
            if k: c['5c5' if my == op == 5 else ('AN' if my > op else ('DN' if my < op else 'egal autre'))] += k
    return c
print(f'Saison {y} : {len(clean)} matchs « propres » (tous les buts en temps reglementaire, sans filet desert)')
print('Buts par situation, deroulement LNH (gardiens en place) :', dict(pbp_str))
for nm, path in (('ancien', OLD), ('v2', NEW)):
    D = pd.read_pickle(path); st = strength(D)
    X = onice(D[D.gameId.isin(clean)]); R = PG[PG.gameId.isin(clean)].merge(X, on=['gameId', 'pid'], how='left').fillna({'gf': 0, 'gaa': 0})
    R = R[R.gameId.isin(set(D.gameId))]
    eq = ((R.gf == R.ongf) & (R.gaa == R.onga)).mean(); eqf = (R.gf == R.ongf).mean()
    print(f'\n[{nm}] buts dans les presences : {int(D.gh.sum() + D.ga.sum())} ; par situation des presences : {dict(st)}')
    print(f'[{nm}] joueur-matchs propres : {len(R)} ; ongf identique {eqf:.4f} ; ongf ET onga identiques {eq:.4f} ; '
          f'somme ongf presences {int(R.gf.sum())} vs player_games {int(R.ongf.sum())} ; ecart absolu moyen {np.abs(R.gf - R.ongf).mean():.4f}')
