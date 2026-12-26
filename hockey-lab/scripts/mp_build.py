import pandas as pd, glob, numpy as np
M = pd.concat([pd.read_pickle(f) for f in glob.glob('/home/claude/lab/mp/*.pkl')])
W = M.pivot_table(index=['playerId', 'season', 'gameId'], columns='situation', values=[c for c in M.columns if c not in ('playerId', 'season', 'gameId', 'gameDate', 'situation')], aggfunc='first')
W.columns = [f'{a}__{b}' for a, b in W.columns]; W = W.reset_index().rename(columns={'playerId': 'pid'})
W.to_pickle('/home/claude/lab/mp_games.pkl')
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); sk = sk[sk.season >= 2015]
J = sk.merge(W, on=['pid', 'gameId'], how='left', suffixes=('', '_mp'))
print('couverture (matchs LNH avec ligne MoneyPuck) par saison :'); print(J.groupby('season')['icetime__all'].apply(lambda x: x.notna().mean()).round(4).to_string())
x = J.dropna(subset=['icetime__all'])
print('saison MP = saison labo :', (x.season == x.season_mp).mean())
print('buts identiques :', (x.g == x['I_F_goals__all']).mean().round(4), '· glace ±10 s :', ((x.toi - x.icetime__all).abs() <= 10).mean().round(4))
print('corr tirs LNH vs xG indiv. par match :', np.corrcoef(x.sog, x['I_F_xGoals__all'])[0, 1].round(3))
