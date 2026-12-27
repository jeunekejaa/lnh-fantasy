"""Table joueur x match MoneyPuck (comparaison ; credit moneypuck.com) -> lab/xg_mp/player_games.pkl, memes colonnes que xg_v4/pg.py.
Entree : lab/mp_games.pkl (scripts/fetch_mp.py puis scripts/mp_build.py du tronc), situation « all ». Match absent de MoneyPuck = ligne absente (manquant)."""
import os, pandas as pd
L = os.environ.get('LAB', '/home/claude/lab') + '/'; os.makedirs(L + 'xg_mp', exist_ok=True)
W = pd.read_pickle(L + 'mp_games.pkl')
M = {'I_F_xGoals__all': 'ixg', 'I_F_shotAttempts__all': 'ishots', 'I_F_goals__all': 'igoals', 'I_F_primaryAssists__all': 'a1', 'I_F_secondaryAssists__all': 'a2',
     'OnIce_F_goals__all': 'ongf', 'OnIce_A_goals__all': 'onga', 'OnIce_F_xGoals__all': 'onxgf', 'OnIce_A_xGoals__all': 'onxga', 'icetime__all': 'toi'}
T = W[['pid', 'season', 'gameId'] + [c for c in M if c in W]].rename(columns=M)
T = T[T.toi.notna()]; T['teamId'] = pd.NA
T[['pid', 'season', 'gameId', 'teamId', 'ixg', 'ishots', 'igoals', 'a1', 'a2', 'ongf', 'onga', 'onxgf', 'onxga', 'toi']].to_pickle(L + 'xg_mp/player_games.pkl')
print('player_games MP :', len(T), 'lignes, saisons', T.season.min(), '-', T.season.max(), '| ixg/buts', round(T.ixg.sum() / T.igoals.sum(), 3))
