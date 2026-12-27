# j3 (audit du 3 janvier) : presences v2 = copie corrigee de scripts/stints_build.py (l'ancien n'est PAS modifie).
# Bogue de l'ancien : la glace est marquee sur [debut, fin) et un evenement (tir, but) a la seconde t est lu a l'indice t,
# donc credite a la presence qui COMMENCE a t (l'unite qui saute sur la glace apres le but / l'arret de jeu).
# Correctifs v2 :
#  1) evenement a la seconde t -> indice t-1 : credite aux joueurs dont la presence verifie debut < t <= fin
#     (meme convention que lab/xg_maison/player_games.pkl, scripts/xgm_pg.py : (A<t)&(B>=t)) ; buts ET xG.
#  2) pointage : le but a t compte a partir de l'indice t (la presence qui commence apres le but voit le nouveau pointage).
#  3) un seul processus (regle du brief), sortie dans un dossier choisi (defaut lab/jan3/E_audit/).
# Le reste (xG simple appris sur 2010-2015, zone de mise au jeu, 3 a 6 patineurs, temps reglementaire) est identique.
# Usage : nice -n 15 python3 scripts/j3_stints_build_v2.py 2022 [2023 ...] [--out DOSSIER]
import gzip, json, glob, numpy as np, pandas as pd, sys, os
os.environ.setdefault('OMP_NUM_THREADS', '1')
L = '/home/claude/lab/'
args = sys.argv[1:]; OUT = L + 'jan3/E_audit/'
if '--out' in args: i = args.index('--out'); OUT = args[i + 1].rstrip('/') + '/'; args = args[:i] + args[i + 2:]
YEARS = [int(a) for a in args]
S = pd.concat([pd.read_pickle(L + f'xg_parts/{y}.pkl') for y in range(2010, 2027)]); S = S[S.en == 0]
from sklearn.linear_model import LogisticRegression
def X_(d): return np.column_stack([np.log1p(d.dist), d.ang / 90, (d.ang / 90) ** 2, d.rebound, d.rush, (d.sk_for - d.sk_ag).clip(-2, 2), d.type.isin(['tip-in', 'deflected']), d.type == 'slap', d.type == 'backhand', d.type == 'wrap-around', d.behind])
tr = S[S.season <= 2015]; m = LogisticRegression(max_iter=500).fit(X_(tr), tr.goal); S['xg'] = m.predict_proba(X_(S))[:, 1]
S = S[S.season.isin(YEARS)]
XG = {}
for g, t, h, x, gl in zip(S.game, S.gsec, S.home, S.xg, S.goal): XG.setdefault(g, []).append((int(t), int(h), x, int(gl)))
del S
def sec(t): a, b = t.split(':'); return int(a) * 60 + int(b)
def ix_ev(t): return t - 1 if t >= 1 else 0          # correctif 1
def one(f):
    try: d = json.load(gzip.open(f))
    except Exception: return None
    p = d['pbp']
    if p.get('gameType') != 2: return None
    gid = p['id']; hid = p['homeTeam']['id']
    sh = d['shifts']; sh = sh['data'] if isinstance(sh, dict) else sh
    sh = [s for s in sh if s.get('typeCode') == 517 and s.get('startTime') and s.get('endTime') and s.get('period', 9) <= 3]
    if not sh: return None
    gks = {r['playerId'] for r in p.get('rosterSpots', []) if r.get('positionCode') == 'G'}
    pids = sorted({s['playerId'] for s in sh if s['playerId'] not in gks}); ix = {q: i for i, q in enumerate(pids)}; team = {}
    M = np.zeros((len(pids), 3600), bool)
    for s in sh:
        if s['playerId'] in gks: continue
        a = (s['period'] - 1) * 1200 + sec(s['startTime']); b = (s['period'] - 1) * 1200 + sec(s['endTime'])
        if b > a: M[ix[s['playerId']], a:min(b, 3600)] = True
        team[s['playerId']] = s['teamId']
    home = np.array([team[q] == hid for q in pids])
    fo = {}; score = np.zeros(3601, int); hs = as_ = 0; ev = []
    for e in p['plays']:
        pr = e['periodDescriptor']['number']
        if pr > 3: continue
        t = (pr - 1) * 1200 + sec(e['timeInPeriod']); x = e.get('details') or {}
        if e['typeDescKey'] == 'faceoff':
            z = x.get('zoneCode'); own = x.get('eventOwnerTeamId')
            if z in ('O', 'D'): fo[t] = (1 if (z == 'O') == (own == hid) else -1)
            else: fo[t] = 0
        if e['typeDescKey'] == 'goal': ev.append((t, x.get('eventOwnerTeamId') == hid))
    for t, h in sorted(ev):
        if h: hs += 1
        else: as_ += 1
        score[t:] = hs - as_                               # correctif 2 (ancien : score[t + 1:])
    xgh = np.zeros(3600); xga = np.zeros(3600); gh = np.zeros(3600); ga = np.zeros(3600)
    for t, h, x, gl in XG.get(gid, []):
        if 0 <= t <= 3600:                                 # un tir a 20:00 de la 3e (t = 3600) -> indice 3599
            i = ix_ev(t)
            if i >= 3600: continue
            if h: xgh[i] += x; gh[i] += gl
            else: xga[i] += x; ga[i] += gl
    keys = [tuple(np.where(M[:, t])[0]) for t in range(3600)]
    out = []; t0 = 0
    for t in range(1, 3601):
        if t == 3600 or keys[t] != keys[t0]:
            k = keys[t0]; hp = [pids[i] for i in k if home[i]]; ap = [pids[i] for i in k if not home[i]]
            if 3 <= len(hp) <= 6 and 3 <= len(ap) <= 6:
                out.append((gid, t0, t - t0, tuple(hp), tuple(ap), fo.get(t0, fo.get(t0 - 1, 9)), int(np.clip(score[t0], -2, 2)), xgh[t0:t].sum(), xga[t0:t].sum(), gh[t0:t].sum(), ga[t0:t].sum()))
            t0 = t
    return out
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for y in YEARS:
        R = []
        for f in sorted(glob.glob(L + f'nhl_raw/{y}/*.json.gz')):
            res = one(f)
            if res: R.extend(res)
        D = pd.DataFrame(R, columns=['gameId', 't0', 'dur', 'hp', 'ap', 'zs', 'sd', 'xgh', 'xga', 'gh', 'ga'])
        D.to_pickle(OUT + f'stints_v2_{y}.pkl'); print(y, len(D), 'presences', round(D.dur.sum() / 3600), 'h', 'buts', int(D.gh.sum() + D.ga.sum()), flush=True)
