"""Simulation des ajouts (28 dec. 2026), semaines reelles, chronologique strict. Usage : python3 sim_ajouts.py <saison> <strategies,...> [equipes]
Ligue : 12 equipes, 21 joueurs (max 3 gardiens), alignement chaque soir 10 F + 6 D + 2 UTIL + 2 G (CONFIG.LINEUP), bareme de la ligue
(CONFIG.SCORING, + 1 par tour du chapeau ; gardien : 3 V - BA + 0,2 ARR + 3 BL + 1 DP, compte s'il a joue).
Repechage serpent avant la saison sur les projections d'avant-saison (patineurs : v7.1 honnete v7c ; gardiens : moteur de l'app x part des departs l'an passe).
Les 11 autres equipes ne bougent pas (limite). Agents libres = tous les joueurs non repeches (rappels compris).
Jour e : alignement choisi avant les matchs avec l'info des jours < e, verrouille pour la journee ; points = FP reels des joueurs alignes.
Transaction decidee le soir du jour e-1 (info des jours <= e-1), compte a partir du jour e (« ajout compte le lendemain »).
Acquisitions par semaine (lun.-dim.) = nombre de jours de la semaine avec >= 1 match LNH ; plusieurs le meme jour permises ; comptees dans la semaine du jour e.
Projections disponibles a la date (rien du futur) :
  patineur : (K*pre + FP saison) / (K + MJ saison), K = 40, pre = v7c honnete (appris sur saisons < s) ; sans v7c : 25e centile du poste (donnee manquante != 0).
  gardien  : FP/depart = (80*moteur + FP saison) / (80 + MJ saison) (formule de l'app) ; part = departs / matchs de l'equipe (>= 3 matchs), sinon part de l'an passe.
  actif = a joue (gardien : en uniforme) au moins 1 des 3 derniers matchs de son equipe ; sinon valeur 0 (blesse, retranche).
  calendrier futur : connu (calendrier LNH publie), equipe = derniere equipe connue.
Strategies : none (aucun ajout) ; c0, c1, c1.5, c2, c2.5 (regle (proj - c) x matchs d'ici dimanche) ; qf (« Que faire ? » weekPlan, plan « Meilleur melange »)."""
import sys, os, json, time, numpy as np, pandas as pd
L = '/home/claude/lab/'; OD = L + 'revalidation/sim/'; os.makedirs(OD, exist_ok=True)
SEASON = int(sys.argv[1]); STRATS = sys.argv[2].split(','); SLOTS = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else list(range(12))
END = {2026: '2026-12-20'}.get(SEASON)   # 2026-27 : derniere semaine complete avec donnees (lab : matchs jusqu'au 22 dec.)
LIN = dict(F=10, D=6, U=2, G=2); NT, RS, GMAX = 12, 21, 3; KSK, KG = 40, 80; PLAN_LTW = 3; AVAIL = 0.88
# ---------------- donnees ----------------
sk = pd.read_pickle(L + 'sk.pkl'); sk = sk[sk.season == SEASON][['pid', 'gameDate', 'team', 'grp', 'fp', 'g']].copy(); sk['fp'] = sk.fp + (sk.g >= 3)
gl = pd.read_pickle(L + 'gl.pkl'); gla = gl.copy()
for c in ('wins', 'goalsAgainst', 'saves', 'shotsAgainst', 'shutouts', 'otLosses', 'gamesStarted', 'timeOnIce'): gla[c] = pd.to_numeric(gla[c], errors='coerce').fillna(0)
gla['fp'] = 3 * gla.wins - gla.goalsAgainst + .2 * gla.saves + 3 * gla.shutouts + gla.otLosses; gla['played'] = ((gla.timeOnIce > 0) | (gla.gamesStarted == 1)).astype(int)
GSH = gla.groupby(['gid', 'season']).agg(fp=('fp', 'sum'), gp=('played', 'sum'), gs=('gamesStarted', 'sum'))
_x = GSH.reset_index(); LGFP = _x[_x.gp >= 20].groupby('season').apply(lambda x: x.fp.sum() / x.gp.sum(), include_groups=False)
g26 = gla[gla.season == SEASON][['gid', 'gameDate', 'team', 'fp', 'played', 'gamesStarted']].copy()
sc = pd.read_pickle(L + 'schedule.pkl'); sc = sc[(sc.season == SEASON) & (sc.gameType == 2)]
if END: sc = sc[sc.date <= '2026-12-29']   # calendrier connu (futur compris) jusqu'au 29 dec.
V = pd.read_pickle(L + f'honest_v71ps_parts/{SEASON}.pkl')[['pid', 'grp', 'v7c']]
days = pd.date_range(sc.date.min(), sc.date.max()).strftime('%Y-%m-%d').tolist(); DI = {d: i for i, d in enumerate(days)}; ND = len(days)
LAST = DI[END] if END else DI[max(set(sk.gameDate) & set(days))]
teams = sorted(set(sc.home) | set(sc.away)); TI = {t: i for i, t in enumerate(teams)}; NTm = len(teams)
TP = np.zeros((ND, NTm), bool)
for d, h, a in zip(sc.date, sc.home, sc.away): TP[DI[d], TI[h]] = TP[DI[d], TI[a]] = True
# joueurs
skp = sk.groupby('pid').agg(grp=('grp', 'last')).reset_index(); gkp = pd.DataFrame({'pid': g26.gid.unique(), 'grp': 'G'})
PL = pd.concat([skp, gkp], ignore_index=True); PL = PL[~PL.pid.duplicated()].reset_index(drop=True); PI = {p: i for i, p in enumerate(PL.pid)}; NP = len(PL)
GRP = np.array(PL.grp.tolist()); isG = GRP == 'G'; isF = GRP == 'F'; isD = GRP == 'D'
vm = dict(zip(V.pid, V.v7c)); q25 = V.groupby('grp').v7c.quantile(.25).to_dict()
PRE = np.array([vm.get(p, np.nan) if g != 'G' else np.nan for p, g in zip(PL.pid, GRP)]); HASPRE = ~np.isnan(PRE)
PRE = np.where(np.isnan(PRE), [q25.get(g, 1.0) for g in GRP], PRE)
def eng(gid):
    lg = LGFP.get(SEASON - 1, 3.5); num, den, has = 50 * lg, 50, False
    for i, k in enumerate((1, 2, 3)):
        if (gid, SEASON - k) in GSH.index:
            r = GSH.loc[(gid, SEASON - k)]
            if r.gp: num += (6, 3, 1)[i] * r.fp; den += (6, 3, 1)[i] * r.gp; has = True
    return num / den
ENG = np.array([eng(p) if g == 'G' else np.nan for p, g in zip(PL.pid, GRP)])
SHLY = np.array([min(.85, max(.1, GSH.loc[(p, SEASON - 1)].gs / 82)) if g == 'G' and (p, SEASON - 1) in GSH.index else .2 for p, g in zip(PL.pid, GRP)])
# matrices jour x joueur : FP reels, presence, equipe
ACT = np.zeros((ND, NP)); APP_ = np.zeros((ND, NP), bool); DRS = np.zeros((ND, NP), bool); TEAMG = np.full((ND, NP), -1)
for p, d, t, f in zip(sk.pid, sk.gameDate, sk.team, sk.fp):
    if d in DI: i, j = DI[d], PI[p]; ACT[i, j] = f; APP_[i, j] = DRS[i, j] = True; TEAMG[i, j] = TI.get(t, -1)
GST = np.zeros((ND, NP))
for p, d, t, f, pl, gs in zip(g26.gid, g26.gameDate, g26.team, g26.fp, g26.played, g26.gamesStarted):
    if d in DI: i, j = DI[d], PI[p]; DRS[i, j] = True; TEAMG[i, j] = TI.get(t, -1); GST[i, j] = gs
    if d in DI and pl: ACT[i, j] = f; APP_[i, j] = True
# equipe connue avant le jour e : derniere equipe vue (< e), sinon 1re equipe de la saison
TEAM = np.zeros((ND, NP), int)
first = np.array([TEAMG[:, j][TEAMG[:, j] >= 0][0] if (TEAMG[:, j] >= 0).any() else 0 for j in range(NP)])
cur = first.copy()
for i in range(ND):
    TEAM[i] = cur; m = TEAMG[i] >= 0; cur = np.where(m, TEAMG[i], cur)
# cumuls < e
cFP = np.vstack([np.zeros(NP), np.cumsum(ACT, 0)])[:ND]; cGP = np.vstack([np.zeros(NP), np.cumsum(APP_, 0)])[:ND]
cGS = np.vstack([np.zeros(NP), np.cumsum(GST, 0)])[:ND]
# matchs de l'equipe joues avant e, et actif (au moins 1 des 3 derniers matchs de son equipe)
TGc = np.vstack([np.zeros(NTm), np.cumsum(TP, 0)])[:ND]
ACTV = np.zeros((ND, NP), bool)
for j in range(NP):
    hist = []
    for i in range(ND):
        t = TEAM[i, j]; tg = TGc[i, t]
        # derniers 3 matchs de l'equipe t avant i
        idx = np.nonzero(TP[:i, t])[0][-3:]
        if tg < 3: ACTV[i, j] = HASPRE[j] or isG[j] or cGP[i, j] > 0
        else: ACTV[i, j] = DRS[idx, j].any()
PROJ = np.where(isG, (KG * ENG + cFP) / (KG + cGP), (KSK * PRE + cFP) / (KSK + cGP))
TGP = TGc[np.arange(ND)[:, None], TEAM]
SHARE = np.where(TGP >= 3, np.minimum(1, cGS / np.maximum(TGP, 1)), SHLY)
VAL = np.where(isG, PROJ * SHARE, PROJ) * ACTV      # valeur d'un match de son equipe (gardien : FP/depart x part)
WEEK = np.array([pd.Timestamp(d).isocalendar()[1] + 100 * pd.Timestamp(d).isocalendar()[0] for d in days])
GAMEDAY = TP.any(1); WLIM = {w: int(GAMEDAY[WEEK == w].sum()) for w in set(WEEK)}
# ---------------- repechage ----------------
inseason = np.array([(cGP[LAST] [j] > 0) or DRS[:LAST + 1, j].any() for j in range(NP)])
DV = np.where(isG, ENG * SHLY * 82, PRE * 82 * AVAIL); DV = np.where(inseason & (HASPRE | isG), DV, -1)
NEED = dict(F=10, D=6, G=2)
def okd(c, g):
    c2 = dict(c); c2[g] += 1
    if c2['G'] > 3 or c2['F'] > 13 or c2['D'] > 9: return False
    return sum(max(c2[k], NEED[k]) for k in NEED) <= RS
order = np.argsort(-DV); taken = np.zeros(NP, bool); ROST = [[] for _ in range(NT)]; CNT = [dict(F=0, D=0, G=0) for _ in range(NT)]
for rd in range(RS):
    for t in (range(NT) if rd % 2 == 0 else range(NT - 1, -1, -1)):
        for j in order:
            if taken[j] or DV[j] < 0: continue
            if okd(CNT[t], GRP[j]): taken[j] = True; ROST[t].append(int(j)); CNT[t][GRP[j]] += 1; break
# ---------------- alignement (vectorise sur les jours et les candidats) ----------------
def lineup_fp(vals, grp):
    """vals : (..., n, H) valeurs d'un match (0 si ne joue pas) ; grp : (n,) -> FP de l'alignement par jour (..., H)"""
    def top(m, k):
        if m.shape[-2] == 0: return np.zeros(m.shape[:-2] + (m.shape[-1],)), m
        s = -np.sort(-m, axis=-2); return s[..., :k, :].sum(-2), s[..., k:, :]
    tF, rF = top(vals[..., grp == 'F', :], LIN['F']); tD, rD = top(vals[..., grp == 'D', :], LIN['D'])
    tU, _ = top(np.concatenate([rF, rD], -2), LIN['U']); tG, _ = top(vals[..., grp == 'G', :], LIN['G'])
    return tF + tD + tU + tG
def members(R, e):
    """alignement reel du jour e (info < e) : indices alignes"""
    R = np.array(R); v = VAL[e, R] * TP[e, TEAM[e, R]]; g = GRP[R]; out = []
    o = R[np.argsort(-v)]; vv = np.sort(v)[::-1]
    F = [p for p, x in zip(o, vv) if GRP[p] == 'F' and x > 0]; Dd = [p for p, x in zip(o, vv) if GRP[p] == 'D' and x > 0]
    U = sorted(F[LIN['F']:] + Dd[LIN['D']:], key=lambda p: -VAL[e, p])[:LIN['U']]
    G = [p for p, x in zip(o, vv) if GRP[p] == 'G' and x > 0][:LIN['G']]
    return F[:LIN['F']] + Dd[:LIN['D']] + U + G
class Ctx:   # vue au moment de la decision (jour e) : valeurs et matchs sur un horizon
    def __init__(s, e, H): s.e = e; s.H = np.array(H, int); s.val = VAL[e]; s.team = TEAM[e]
    def M(s, R, H=None):
        H = s.H if H is None else np.array(H, int); R = np.asarray(R)
        return s.val[R][..., None] * TP[H][:, s.team[R]].swapaxes(0, -1) if R.ndim == 1 else s.val[R][..., None] * np.moveaxis(TP[H][:, s.team[R]], 0, -1)
    def fp(s, R, H=None): return lineup_fp(s.M(R, H), GRP[np.asarray(R)]).sum(-1) if np.asarray(R).ndim == 1 else None
    def fp_batch(s, Rs, H=None):   # Rs : (c, n) memes groupes par colonne non garantis -> on traite par roster
        Rs = np.asarray(Rs); H = s.H if H is None else np.array(H, int)
        out = np.empty(len(Rs))
        # regrouper par composition de postes
        keys = {}
        for i, r in enumerate(Rs): keys.setdefault(tuple(sorted(GRP[r])), []).append(i)
        for _, ii in keys.items():
            rr = Rs[ii]; o = np.argsort(GRP[rr], axis=1, kind='stable'); rr = np.take_along_axis(rr, o, 1)
            m = s.val[rr][..., None] * np.moveaxis(TP[H][:, s.team[rr]], 0, -1)
            out[ii] = lineup_fp(m, GRP[rr[0]]).sum(-1)
        return out
def plays(e, p, d): return TP[d, TEAM[e, p]]
# ---------------- regle (proj - c) x matchs d'ici dimanche ----------------
def rule_moves(R, free, e, left, c):
    wk = [d for d in range(e, ND) if WEEK[d] == WEEK[e]]; moves = []
    R = list(R)
    for _ in range(left):
        best = None
        for pos in ('F', 'D'):
            mine = sorted([p for p in R if GRP[p] == pos], key=lambda p: VAL[e, p])[:3]
            gm = lambda p: int(sum(plays(e, p, d) for d in wk))
            val = lambda p: (VAL[e, p] - c) * gm(p)
            if not mine: continue
            w = min(mine, key=val)
            cand = [p for p in free if GRP[p] == pos and ACTV[e, p]]
            if not cand: continue
            vv = np.array([val(p) for p in cand]); p = cand[int(np.argmax(vv))]
            gain = vv.max() - val(w)
            if gain > .15 * max(1, gm(p)) and (best is None or gain > best[0]): best = (gain, p, w)
        if best is None: break
        _, p, w = best; R.remove(w); R.append(p); free.discard(p); free.add(w); moves.append((p, w))
    return R, moves
# ---------------- « Que faire ? » : weekPlan (Interface.html), plan « Meilleur melange » (objectif « Meilleurs moves ») ----------------
def qf_moves(R0, free, e, left, used_names):
    wk = [d for d in range(e, ND) if WEEK[d] == WEEK[e]]
    if not wk or left <= 0: return list(R0), []
    n = min(7, left); C = Ctx(e, wk); val = VAL[e]; model = PROJ[e]
    endd = wk[-1]; f28 = [d for d in range(endd + 1, min(ND, endd + 29))]
    freeL = [p for p in free if ACTV[e, p] and (isG[p] or cGP[e, p] >= 3 or HASPRE[p])]
    def faPool(H, used): # patineurs libres qui jouent un des jours H, tries par projection
        return sorted([p for p in freeL if not isG[p] and p not in used and any(plays(e, p, d) for d in H)], key=lambda p: -model[p])[:150]
    def faPoolG(H, used):
        c = [p for p in freeL if isG[p] and p not in used and any(plays(e, p, d) for d in H) and SHARE[e, p] >= .4]
        return sorted(c, key=lambda p: -sum(val[p] for d in H if plays(e, p, d)))[:6]
    repl = {}
    for p in faPool(wk, set()) + faPoolG(wk, set()): repl[GRP[p]] = max(repl.get(GRP[p], 0), model[p])
    # ltValue (sur les 28 jours apres dimanche, roster de depart)
    LT = {}
    if f28:
        R0a = np.array(R0); sk_ = [p for p in R0 if not isG[p] and ACTV[e, p]]
        weakest = min(sk_, key=lambda p: model[p]) if sk_ else None
        ref = [p for p in R0 if p != weakest]; base = C.fp(R0a, f28); baseRef = C.fp(np.array(ref), f28)
        gk = sorted([p for p in R0 if isG[p] and ACTV[e, p]], key=lambda p: model[p] * SHARE[e, p])
        refG = [p for p in R0 if p != gk[0]] if len(gk) > LIN['G'] else list(R0); baseG = C.fp(np.array(refG), f28)
        def ltv(x):
            if x in LT: return LT[x]
            g = sum(plays(e, x, d) for d in f28); mine = x in R0
            if isG[x]:
                add = base - C.fp(np.array([q for q in R0 if q != x]), f28) if mine else C.fp(np.array(refG + [x]), f28) - baseG
                v = max(0, add / g) if g else 0
            else:
                add = base - C.fp(np.array([q for q in R0 if q != x]), f28) if mine else C.fp(np.array(ref + [x]), f28) - baseRef
                fit = max(0, min(1, add / (model[x] * g))) if g and model[x] > 0 else (0 if not ACTV[e, x] else 1)
                v = model[x] * fit * AVAIL
            LT[x] = v; return v
    else: ltv = lambda x: 0.0
    def dropCands(r):
        s = sorted([p for p in r if not isG[p]], key=lambda p: model[p])[:6]
        G = sorted([p for p in r if isG[p] and ACTV[e, p]], key=lambda p: -model[p] * SHARE[e, p])
        return s + G[LIN['G']:]
    def leavesHole(r, w, p):
        if GRP[w] == GRP[p]: return False
        if isG[p] and sum(1 for q in r if isG[q] and q != w) >= GMAX: return True
        need = LIN.get(GRP[w], 0)
        return sum(1 for q in r if GRP[q] == GRP[w] and q != w and ACTV[e, q]) < need
    def expand(st, d, rem):
        if st['acq'] >= n: return []
        pd_ = [p for p in faPool([d], st['used']) if plays(e, p, d)]
        pool = [p for p in pd_ if isF[p]][:10] + [p for p in pd_ if isD[p]][:6] + faPoolG([d], st['used'])
        dc = dropCands(st['r']); drops = dc + [p for p in st['added'] if p in st['r'] and p not in dc]
        okDrop = lambda w: w in st['added'] or model[w] <= repl.get(GRP[w], 0) + .1
        cands = []
        for p in pool:
            for w in drops:
                if leavesHole(st['r'], w, p) or not okDrop(w): continue
                cands.append((p, w))
        if not cands: return []
        base = C.fp(np.array(st['r']), rem)
        Rs = np.array([[q for q in st['r'] if q != w] + [p] for p, w in cands])
        g = C.fp_batch(Rs, rem) - base
        out = []
        for (p, w), gi, r in zip(cands, g, Rs):
            v = gi + PLAN_LTW * (ltv(p) - ltv(w))
            if v >= 1: out.append((v, p, w, gi, list(r)))
        out.sort(key=lambda x: -x[0])
        return [dict(r=o[4], used=st['used'] | {o[1], o[2]}, added=st['added'] + [o[1]], moves=st['moves'] + [(o[1], o[2], o[3], d)],
                     acq=st['acq'] + 1, done=st['done'], lt=st['lt'] + ltv(o[1]) - ltv(o[2])) for o in out[:4]]
    startFp = C.fp(np.array(R0), wk)
    states = [dict(r=list(R0), used=set(used_names), added=[], moves=[], acq=0, done=0.0, lt=0.0)]
    for i, d in enumerate(wk):
        rem = wk[i:]; after = wk[i + 1:]; cand = []
        for st in states:
            cand.append(st)
            for s1 in expand(st, d, rem):
                cand.append(s1)
                for s2 in expand(s1, d, rem)[:2]: cand.append(s2)
        best = {}
        for st in cand:
            s = dict(st); s['done'] = st['done'] + C.fp(np.array(st['r']), [d])
            s['est'] = s['done'] + (C.fp(np.array(s['r']), after) if after else 0) + PLAN_LTW * s['lt']
            k = (tuple(sorted(s['r'])), s['acq'])
            if k not in best or best[k]['est'] < s['est']: best[k] = s
        states = sorted(best.values(), key=lambda s: -s['est'])[:8]
    top = max(states, key=lambda s: s['done'] + PLAN_LTW * s['lt'])
    if top['done'] + PLAN_LTW * top['lt'] - startFp < 1: return list(R0), []
    R = list(R0); mv = []
    for p, w, g, d in top['moves']:
        if d != e: continue
        R.remove(w); R.append(p); free.discard(p); free.add(w); mv.append((p, w))
    return R, mv
# ---------------- boucle ----------------
def run(slot, strat):
    R = list(ROST[slot]); free = set(j for j in range(NP) if not taken[j]); used = {}; tot = 0.0; wkfp = {}; nadd = 0
    for e in range(LAST + 1):
        w = WEEK[e]
        if e > 0 and strat != 'none' and GAMEDAY[e]:
            left = WLIM[w] - used.get(w, 0)
            if left > 0:
                if strat == 'qf': R, mv = qf_moves(R, free, e, left, set())
                else: R, mv = rule_moves(R, free, e, left, float(strat[1:]))
                used[w] = used.get(w, 0) + len(mv); nadd += len(mv)
        if GAMEDAY[e]:
            f = ACT[e, members(R, e)].sum(); tot += f; wkfp[int(w)] = wkfp.get(int(w), 0) + f
    return dict(season=SEASON, slot=slot, strat=strat, fp=tot, adds=nadd, weeks=wkfp)
if __name__ == '__main__':
    for strat in STRATS:
        for slot in SLOTS:
            fn = OD + f'{SEASON}_{strat}_{slot}.json'
            if os.path.exists(fn): continue
            t0 = time.time(); r = run(slot, strat); r['sec'] = round(time.time() - t0, 1)
            json.dump(r, open(fn, 'w')); print(SEASON, strat, slot, round(r['fp'], 1), 'ajouts', r['adds'], f"{r['sec']} s", flush=True)
