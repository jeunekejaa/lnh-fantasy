"""Simulations de repêchage avec un bassin HONNÊTE (septembre), 2016-17 à 2025-26, 12 positions × 3 tirages = 360 repêchages par stratégie.
Bassin : patineurs avec 1+ match LNH dans l'une des 2 saisons précédentes (v7.1 strict refait sur TOUS les admissibles, y compris ceux qui finiront à 0 match),
moins ceux qui ne sont jamais revenus dans la LNH (retraite ou départ, connus avant le repêchage) ; + tous les espoirs du modèle B (AHL, LCH, et repêchés
de toutes ligues), avec leurs FP réels (souvent 0) ; + gardiens G5. Jugement : FP réels de l'alignement, avec ballottage (comme draft_mv).
D0 = ancien bassin (seulement ceux qui ont joué, recrues comprises, projetées par v7.1) : mesure l'effet de la fuite.
D1 = bassin honnête, v7.1 seul (les espoirs sans match LNH récent ne sont jamais choisis) · D2 = espoirs classés par B2 (FP prévus)
D3 = B2 × P(jouer) (double pénalité, témoin) · D4 = P(dépasser le seuil) × FP moyen des recrues qui le dépassent.
Variante C1 : mêmes stratégies avec v7 (sans C1) pour les patineurs."""
import glob, os, numpy as np, pandas as pd, sys
WF = float(os.environ.get('WF', '1')); WM = os.environ.get('WM', 'adp')
V71 = pd.concat([pd.read_pickle(f) for f in glob.glob('/home/claude/lab/honest_v71_parts/*.pkl')])
V7 = pd.concat([pd.read_pickle(f) for f in glob.glob('/home/claude/lab/honest_v7_parts/*.pkl')])[['season', 'pid', 'v7']]
B = pd.read_pickle('/home/claude/lab/modelB.pkl'); B['season'] = B.year + 1
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); TOT = sk.groupby(['season', 'pid']).agg(act=('fp', 'sum'), gpa=('gameId', 'size')).reset_index()
GS = sk.groupby(['season', 'team']).gameId.nunique().groupby('season').median().to_dict()
later = sk.groupby('pid').season.max().to_dict()
Gk = pd.read_pickle('/home/claude/lab/goalie_testA.pkl'); Gk['proj'] = Gk['fp_G4-2'].clip(lower=5)
NT, R_ = 12, 21; NEED = {'F': 10, 'D': 6, 'G': 2}
def ok(c, g):
    c2 = dict(c); c2[g] += 1
    if c2['G'] > 3 or c2['F'] > 13 or c2['D'] > 9: return False
    return sum(max(c2[k], NEED[k]) for k in NEED) <= R_
def lineup(pl, rep):
    F = sorted([t for g, t in pl if g == 'F'] + [rep['F']] * 3, reverse=True); D = sorted([t for g, t in pl if g == 'D'] + [rep['D']] * 3, reverse=True)
    G = sorted([t for g, t in pl if g == 'G'] + [rep['G']] * 2, reverse=True)
    return sum(F[:10]) + sum(D[:6]) + sum(sorted(F[10:] + D[6:], reverse=True)[:2]) + sum(G[:2])
res, picks = [], []
for s in range(2016, 2026):
    G_ = GS[s]
    v = V71[V71.season == s].merge(V7, on=['season', 'pid'], how='left').merge(TOT[TOT.season == s][['pid', 'act', 'gpa']], on='pid', how='left').fillna({'act': 0, 'gpa': 0})
    v['recent'] = v.gp1.notna() | (v.gp2.notna() if 'gp2' in v else False)
    v = v[~((v.gpa == 0) & (v.pid.map(later).fillna(0) <= s))]                       # retraite / départ connus avant le repêchage
    b = B[B.season == s].copy(); b['grp'] = np.where(b.D == 1, 'D', 'F')
    b = b.merge(TOT[TOT.season == s][['pid', 'act']], on='pid', how='left'); b['act'] = b.fp_next
    hon_v = v[v.recent]; inB = set(b.pid.dropna().astype(int))
    pros = b[~b.pid.isin(hon_v.pid)]                                                   # espoirs sans match LNH récent
    gk = Gk[Gk.season == s]
    def pool(kind, model):
        if kind == 'leak':                                                             # ancien bassin : tous ceux qui ont joué (recrues comprises), rien d'autre
            x = v[v.gpa > 0]; sk_ = pd.DataFrame({'grp': x.grp, 'proj': x[model] * G_, 'act': x.act, 'gpa': x.gpa, 'adp': (0.6 * x.fpg1.fillna(x[model]) + 0.4 * x.base.fillna(x.fpg1.fillna(x[model]))) * G_, 'pro': 0, 'pid': x.pid})
        else:
            x = hon_v; sk_ = pd.DataFrame({'grp': x.grp, 'proj': x[model] * G_, 'act': x.act, 'gpa': x.gpa, 'adp': (0.6 * x.fpg1.fillna(x[model]) + 0.4 * x.base.fillna(x.fpg1.fillna(x[model]))) * G_, 'pro': 0, 'pid': x.pid})
            # moins de 82 matchs en carrière et présent dans le modèle B : il garde aussi ses valeurs B
            bb = b.dropna(subset=['pid']).assign(pid=lambda d: d.pid.astype(int)).drop_duplicates('pid').set_index('pid')
            for c in ('B2', 'p_play', 'p_rel', 'fp_if_rel'): sk_[c] = sk_.pid.map(bb[c]) if len(bb) else np.nan
            pr = pd.DataFrame({'grp': pros.grp, 'proj': 0.0, 'act': pros.act, 'gpa': pros.gp_next, 'adp': pros.B2, 'pro': 1, 'pid': pros.pid,
                               'B2': pros.B2, 'p_play': pros.p_play, 'p_rel': pros.p_rel, 'fp_if_rel': pros.fp_if_rel})
            sk_ = pd.concat([sk_, pr], ignore_index=True)
        gg = pd.DataFrame({'grp': 'G', 'proj': gk.proj.values, 'act': gk.fp.values, 'gpa': np.nan, 'adp': gk.fp1.fillna(40).values * G_ / 82, 'pro': 0})
        return pd.concat([sk_, gg], ignore_index=True).reset_index(drop=True)
    def score(P, strat):
        sc = P.proj.values.copy(); hasB = P['B2'].notna().values if 'B2' in P else np.zeros(len(P), bool)
        if strat == 'D2': sc[hasB] = P.B2.values[hasB]
        if strat == 'D3': sc[hasB] = (P.B2 * P.p_play).values[hasB]
        if strat == 'D4': sc[hasB] = (P.p_rel * P.fp_if_rel).values[hasB]
        if strat in ('D2', 'D3', 'D4'):                                                # un joueur avec passé LNH récent : le meilleur des deux n'est pas permis, on garde B s'il existe
            pass
        return sc
    configs = [('D0', 'leak', 'v7c'), ('D1', 'hon', 'v7c'), ('D2', 'hon', 'v7c'), ('D3', 'hon', 'v7c'), ('D4', 'hon', 'v7c'), ('D0_v7', 'leak', 'v7'), ('D1_v7', 'hon', 'v7'), ('D2_v7', 'hon', 'v7')]
    PP = {(k, m): pool(k, m) for k, m in {(c[1], c[2]) for c in configs}}
    for slot in range(NT):
        for rep in range(3):
            row = {'season': s, 'slot': slot + 1}
            for name, kind, model in configs:
                P = PP[(kind, model)]; n = len(P); grp = P.grp.values; act = P.act.values
                rng = np.random.default_rng(s * 100 + slot * 3 + rep); o_opp = np.argsort(-(P.adp.fillna(0).values * (1 + rng.normal(0, .12, n))))
                sc = score(P, name.split('_')[0]) if kind == 'hon' else P.proj.values
                o_me = np.argsort(-sc); order = [i for r in range(R_) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
                tk = np.zeros(n, bool); Cn = [{'F': 0, 'D': 0, 'G': 0} for _ in range(NT)]; mine = []
                for t in order:
                    i = next((j for j in (o_me if t == slot else o_opp) if not tk[j] and ok(Cn[t], grp[j])), None)
                    if i is None: continue
                    tk[i] = True; Cn[t][grp[i]] += 1
                    if t == slot: mine.append(i)
                fa = P[~tk]; repv = {g: WF * (fa[fa.grp == g].nlargest(12, 'proj' if g == 'G' else 'adp').act.mean() if WM == 'adp' else fa[fa.grp == g].nlargest(12, 'act').act.mean()) for g in NEED}
                val = [(grp[i], act[i] + (0.5 * (G_ - P.gpa.values[i]) * repv[grp[i]] / G_ if grp[i] != 'G' and P.gpa.values[i] == P.gpa.values[i] else 0)) for i in mine]
                row[name] = lineup(val, repv); row['pros_' + name] = int(P.pro.values[mine].sum()); row['zero_' + name] = int(sum((grp[i] != 'G') and P.gpa.values[i] == 0 for i in mine))
                if rep == 0 and name in ('D1', 'D2', 'D4'):
                    for k, i in enumerate(mine):
                        if P.pro.values[i] or (('B2' in P) and P.B2.notna().values[i]): picks.append((name, s, slot + 1, k + 1, P.pid.values[i], act[i]))
            res.append(row)
    print(s, f'bassin honnête : {len(hon_v)} patineurs avec passé LNH récent (dont {int((hon_v.gpa == 0).sum())} finiront à 0 match) + {len(pros)} espoirs · ancien bassin : {int((v.gpa > 0).sum())}', flush=True)
D = pd.DataFrame(res); D.to_pickle(f'/home/claude/lab/draft_honest_{WM}_{WF}.pkl'); 
