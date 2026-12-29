"""g-1.0 RECONSTRUIT (28 dec. 2026) : probabilite de depart des gardiens (logit conditionnel des departs).
Source EXACTE : startProb_() de l'assistant-1.0 (lab/_recup_Code.gs, coefficients A.G10) : memes variables, memes coefficients, meme option
« autre gardien » (exp(autre) au denominateur). Les scripts du labo (r6_gk, r6_start_build, r6_start_week) sont perdus : seules la
fenetre hebdomadaire et le repli sont reconstruits ici (choix documentes) :
- historique = 30 derniers matchs de l'equipe AVANT le lundi (gl.pkl + gl_ext.pkl, equivalent des boxscores api-web lus par Code.gs) ;
- « % de partir » (valeur) = probabilite pour le PREMIER match de l'equipe dans la semaine (calcul identique a Code.gs, ymd = date du match) ;
- « valeur semaine » = departs attendus = somme des probabilites sur les matchs de la semaine. Les partants des matchs precedents de la
  semaine sont inconnus au lundi : on enumere exactement les suites possibles de partants (chaque match ajoute a l'historique un depart du
  gardien tire, avec buts et tirs accordes moyens de l'equipe et 0,5 victoire ; le partant est inscrit avec le gardien le plus probable des
  autres comme auxiliaire), ponderees par leurs probabilites g-1.0 (branches < 0,5 % coupees). (Une 1re version gardait l'historique fige au
  lundi : pire que le repli sur les matchs 2 a 4 de la semaine, abandonnee.)
Repli de comparaison (definition de l'app perdue) : part des departs sur les 10 derniers matchs, lissee (+0,5), normalisee.
Usage : g10.py AAAA-MM-JJ (un lundi) -> lab/journal_modeles/g10_<lundi>.csv"""
import os, sys, math, json
import numpy as np, pandas as pd
L = '/home/claude/lab/'; J = L + 'journal_modeles/'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
C = dict(autre=-6.0958, lsh10=0.4915, lshs=0.361, b2b2=0.0912, b2b1=-0.0802, x_shb=-1.172, rest=0.1114, dslq=-0.1754, dsl1=-0.6256,
         started_last=-0.3845, streak=-0.059, x_b2b=-0.6256, x_lga=-0.1836, x_lW=0.2967, x_lsa=0.2031, gsla_q=-0.8561, others_active=-0.5914, x_oth=-1.4681)
VERSION = 'g-1.0'

def load_gl():
    gl = pd.read_pickle(L + 'gl.pkl')[['gameId', 'date', 'season', 'gid', 'goalieFullName', 'team', 'gamesStarted', 'goalsAgainst', 'shotsAgainst', 'wins']]
    if os.path.exists(J + 'gl_ext.pkl'):
        e = pd.read_pickle(J + 'gl_ext.pkl'); e = e[~e.gameId.isin(gl.gameId)].copy()
        full = gl.drop_duplicates('gid', keep='last').set_index('gid').goalieFullName
        e['goalieFullName'] = e.gid.map(full).fillna(e.goalieFullName)      # noms complets de gl.pkl quand le gardien y est
        gl = pd.concat([gl, e[gl.columns]], ignore_index=True)
    gl['date'] = pd.to_datetime(gl.date); return gl

def hist_of(gl, team, before, season):
    x = gl[(gl.team == team) & (gl.date < before) & (gl.season == season)]      # Code.gs : calendrier de la saison en cours seulement
    ids = sorted(x.gameId.unique())[-30:]; x = x[x.gameId.isin(ids)].sort_values(['date', 'gameId'])
    H = [dict(d=d, gk=[dict(id=int(r.gid), name=r.goalieFullName, st=bool(r.gamesStarted), ga=int(r.goalsAgainst), sa=int(r.shotsAgainst), w=int(r.wins))
                       for r in g.itertuples()]) for (gid_, d), g in x.groupby(['gameId', 'date'], sort=False)]
    H.sort(key=lambda h: h['d']); return H

def start_prob(H, ymd, prev, nxt, extra_games=0):
    """startProb_ de Code.gs. H = historique (liste chronologique), ymd = date du match, prev / nxt = dates du match precedent / suivant de l'equipe."""
    ymd = pd.Timestamp(ymd)
    b2b2 = 1 if prev is not None and (ymd - prev).days == 1 else 0
    b2b1 = 1 if nxt is not None and (nxt - ymd).days == 1 else 0
    rest = min(4, round((ymd - prev).days)) if prev is not None else 3
    names = {}
    for h in H:
        for g in h['gk']: names[g['id']] = g['name']
    st = [next((g['id'] for g in h['gk'] if g['st']), None) for h in H]; l10 = st[-10:]
    out = []
    for gid, nm in names.items():
        mine = [(i, h['d'], next(x for x in h['gk'] if x['id'] == gid)) for i, h in enumerate(H) if any(x['id'] == gid for x in h['gk'])]
        starts = [m for m in mine if m[2]['st']]; ls = starts[-1] if starts else None
        streak = 0
        for i in range(len(st) - 1, -1, -1):
            if st[i] == gid: streak += 1
            else: break
        sh10 = sum(1 for x in l10 if x == gid) / max(1, len(l10)); shs = sum(1 for x in st if x == gid) / max(1, len(st))
        dsl = min(30, round((ymd - ls[1]).days)) if ls else 30; dsl = max(dsl, 0)
        sl = 1 if st and st[-1] == gid else 0
        gsla = min(20, len(H) - 1 - mine[-1][0] + extra_games) if mine else 20
        oth = len([o for o in names if o != gid and any(any(g['id'] == o for g in h['gk']) for h in H[-5:])])
        lg = ls[2] if ls else dict(ga=0, w=0, sa=0)
        u = (C['lsh10'] * math.log(sh10 + .05) + C['lshs'] * math.log(shs + .05) + C['b2b2'] * b2b2 + C['b2b1'] * b2b1 + C['x_shb'] * sh10 * b2b2
             + C['rest'] * rest + C['dslq'] * math.log1p(dsl) + C['dsl1'] * (1 if dsl <= 1 else 0) + C['started_last'] * sl + C['streak'] * min(streak, 10)
             + C['x_b2b'] * sl * b2b2 + C['x_lga'] * sl * lg['ga'] + C['x_lW'] * sl * lg['w'] + C['x_lsa'] * sl * lg['sa'] / 30
             + C['gsla_q'] * math.log1p(gsla) + C['others_active'] * oth + C['x_oth'] * sh10 * (1 if oth == 0 else 0))
        out.append(dict(gid=gid, name=nm, u=u, sh10=sh10, n10=sum(1 for x in l10 if x == gid), k10=len(l10)))
    den = sum(math.exp(x['u']) for x in out) + math.exp(C['autre'])
    for x in out: x['p'] = math.exp(x['u']) / den
    # repli : part des departs sur 10 matchs, lissee
    k = len(out); tot = sum(x['n10'] + .5 for x in out)
    for x in out: x['p_repli'] = (x['n10'] + .5) / tot if tot else np.nan
    return sorted(out, key=lambda x: -x['p'])

def team_sched(team, season, sched):
    s = sched[((sched.home == team) | (sched.away == team))].copy(); s['d'] = pd.to_datetime(s.date); return s.sort_values('d')

def full_sched(season, monday=None):
    S = pd.read_pickle(L + 'schedule.pkl'); S = S[(S.gameType == 2) & (S.season == season)][['gameId', 'date', 'home', 'away']]
    if monday is not None:
        import maj_donnees as MD
        e = (pd.Timestamp(monday) + pd.Timedelta(days=13)).date().isoformat()
        if e > S.date.max():
            A = MD.schedule(S.date.min(), e)[['gameId', 'date', 'home', 'away']]
            S = pd.concat([S, A[~A.gameId.isin(S.gameId)]], ignore_index=True)
    return S

def week_game_probs(H, T, wk):
    """probabilites par match de la semaine (enumeration des partants precedents), liste de dict gid -> p."""
    ga_m = np.mean([g['ga'] for h in H for g in h['gk'] if g['st']] or [3.0]); sa_m = np.mean([g['sa'] for h in H for g in h['gk'] if g['st']] or [28.0])
    paths = [(1.0, H)]; res = []
    for j, g in enumerate(wk.itertuples()):
        prev = T[T.d < g.d].d.max(); prev = None if pd.isna(prev) else prev
        nx = T[T.d > g.d].d.min(); nx = None if pd.isna(nx) else nx
        new = []; acc = {}
        for w, Hp in paths:
            P = start_prob(Hp, g.d, prev, nx)
            for x in P:
                acc[x['gid']] = acc.get(x['gid'], 0.0) + w * x['p']
                if w * x['p'] >= .005 and j < len(wk) - 1:
                    bk = next((y for y in P if y['gid'] != x['gid']), None)
                    gk = [dict(id=x['gid'], name=x['name'], st=True, ga=ga_m, sa=sa_m, w=.5)] + ([dict(id=bk['gid'], name=bk['name'], st=False, ga=0, sa=0, w=0)] if bk else [])
                    new.append((w * x['p'], (Hp[1:] if len(Hp) >= 30 else Hp) + [dict(d=g.d, gk=gk)]))
        tot = sum(w for w, _ in paths); res.append({k: v / tot for k, v in acc.items()}); paths = new
    return res

def week_probs(monday, gl=None, sched=None):
    m = pd.Timestamp(monday); assert m.weekday() == 0, 'la date doit etre un lundi'
    s = m.year if m.month >= 8 else m.year - 1
    gl = load_gl() if gl is None else gl; gl = gl[gl.date < m]              # garde-fou : rien du lundi ou apres
    sched = full_sched(s, m) if sched is None else sched
    rows = []
    for team in sorted(set(sched.home) | set(sched.away)):
        T = team_sched(team, s, sched); wk = T[(T.d >= m) & (T.d < m + pd.Timedelta(days=7))]
        if not len(wk): continue
        H = hist_of(gl, team, m, s)
        if not H: continue
        PW = week_game_probs(H, T, wk); g0 = wk.iloc[0]
        prev = T[T.d < g0.d].d.max(); nx = T[T.d > g0.d].d.min()
        P0 = {x['gid']: x for x in start_prob(H, g0.d, None if pd.isna(prev) else prev, None if pd.isna(nx) else nx)}
        acc = {gid: dict(gid=gid, name=x['name'], team=team, n_games=len(wk), p_first=x['p'], p_repli_first=x['p_repli'],
                         exp_starts=sum(P.get(gid, 0.0) for P in PW)) for gid, x in P0.items()}
        rows += list(acc.values())
    return pd.DataFrame(rows).sort_values(['team', 'p_first'], ascending=[True, False])

def retro(mondays):
    """log loss des departs reels, semaine figee au lundi (comme la capture) et version « jour meme » (Code.gs)."""
    gl = load_gl(); out = []
    for m in mondays:
        m = pd.Timestamp(m); s = m.year if m.month >= 8 else m.year - 1; S = full_sched(s)
        for team in sorted(set(S.home) | set(S.away)):
            T = team_sched(team, s, S); wk = T[(T.d >= m) & (T.d < m + pd.Timedelta(days=7))]
            if not len(wk): continue
            H = hist_of(gl, team, m, s)
            if len(H) < 3: continue
            PW = week_game_probs(H, T, wk)
            for j, g in enumerate(wk.itertuples()):
                act = gl[(gl.gameId == g.gameId) & (gl.team == team) & (gl.gamesStarted == 1)].gid
                if not len(act): continue
                prev = T[T.d < g.d].d.max(); nx = T[T.d > g.d].d.min()
                prev = None if pd.isna(prev) else prev; nx = None if pd.isna(nx) else nx
                Hd = hist_of(gl, team, g.d, s)                                      # version jour meme (partants precedents connus)
                Pd = {x['gid']: x for x in start_prob(Hd, g.d, prev, nx)}; P = PW[j]
                a = int(act.iloc[0]); top = max(P, key=P.get) if P else None
                R0 = {x['gid']: x['p_repli'] for x in start_prob(H, g.d, prev, nx)}; topr = max(R0, key=R0.get) if R0 else None
                for gid in set(P) | set(Pd):
                    out.append(dict(monday=m, gameId=g.gameId, team=team, j=j, gid=gid, started=int(gid == a), p_g10=P.get(gid, 0.0), p_repli=R0.get(gid, 0.0),
                                    p_jour=Pd[gid]['p'] if gid in Pd else 0.0, p_repli_jour=Pd[gid]['p_repli'] if gid in Pd else 0.0,
                                    top_g10=gid == top, top_repli=gid == topr, starter_known=a in P))
    G = pd.DataFrame(out)
    # log loss multinomial (par match-equipe) : -log p(partant reel) ; partant inconnu -> probabilite « autre »
    return G

if __name__ == '__main__':
    d = sys.argv[1]; P = week_probs(d); P.to_csv(f'{J}g10_{d}.csv', index=False)
    print(len(P), 'gardiens ->', f'{J}g10_{d}.csv'); print(P.head(12).to_string(index=False))
