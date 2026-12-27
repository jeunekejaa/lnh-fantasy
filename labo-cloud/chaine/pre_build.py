"""Matchs preparatoires -> lab/pre_players.csv (y, gameId, pid, toi [s], g, a, sog), lu par strict_v71_honest / v71ps.py.
Source : lab/pre/<gameId>.json (scripts/fetch_preseason.py). Joueurs a 0 s de glace gardes (filtres ensuite par toi > 0)."""
import json, glob, os, pandas as pd
L = os.environ.get('LAB', '/home/claude/lab'); rows = []
for f in sorted(glob.glob(f'{L}/pre/*.json')):
    d = json.load(open(f)); b = d.get('box') or {}
    for side in ('homeTeam', 'awayTeam'):
        for grp in ('forwards', 'defense'):
            for x in (b.get(side) or {}).get(grp, []):
                m, s = (x.get('toi') or '0:00').split(':')
                rows.append(dict(y=d['y'], gameId=int(os.path.basename(f)[:-5]), pid=x['playerId'], toi=int(m) * 60 + int(s), g=x.get('goals', 0), a=x.get('assists', 0), sog=x.get('sog', 0)))
P = pd.DataFrame(rows); P.to_csv(f'{L}/pre_players.csv', index=False)
print('pre_players.csv :', len(P), 'lignes,', P.gameId.nunique(), 'matchs ; par saison', P.groupby('y').gameId.nunique().to_dict())
