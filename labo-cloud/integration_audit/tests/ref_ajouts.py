"""Référence Python de la règle des ajouts : copie de rule_moves (revalidation/sim_ajouts.py), sur des entrées en dictionnaires.
Entrée (stdin, JSON) : liste de cas {mine, free, games, left, c} ; sortie : liste de listes de [add_id, drop_id]."""
import sys, json
import numpy as np
def rule_moves(mine_l, free_l, games, left, c):
    P = {p['id']: p for p in mine_l + free_l}
    VAL = {i: (p['proj'] if p['active'] else 0) for i, p in P.items()}
    GRP = {i: p['grp'] for i, p in P.items()}
    gm = lambda p: games.get(P[p]['nhl'], 0)
    R = [p['id'] for p in mine_l]; free = [p['id'] for p in free_l]; moves = []
    for _ in range(left):
        best = None
        for pos in ('F', 'D'):
            mine = sorted([p for p in R if GRP[p] == pos], key=lambda p: VAL[p])[:3]
            val = lambda p: (VAL[p] - c) * gm(p)
            if not mine: continue
            w = min(mine, key=val)
            cand = [p for p in free if GRP[p] == pos and P[p]['active']]
            if not cand: continue
            vv = np.array([val(p) for p in cand]); p = cand[int(np.argmax(vv))]
            gain = vv.max() - val(w)
            if gain > .15 * max(1, gm(p)) and (best is None or gain > best[0]): best = (gain, p, w)
        if best is None: break
        _, p, w = best; R.remove(w); R.append(p); free.remove(p); free.append(w); moves.append([p, w])
    return moves
print(json.dumps([rule_moves(k['mine'], k['free'], k['games'], k['left'], k['c']) for k in json.load(sys.stdin)]))
