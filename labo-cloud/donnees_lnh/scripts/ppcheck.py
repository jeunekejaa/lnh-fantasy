"""Controle exhaustif : buts en AN reconstruits (equipe) contre powerPlayGoals des boxscores officiels, par saison."""
import json, sys, pandas as pd
for y in map(int, sys.argv[1:]):
    s = pd.DataFrame(json.load(open(f'/home/claude/lab/raw/skater_summary_{y}{y+1}.json'))); t = pd.DataFrame(json.load(open(f'/home/claude/lab/raw/team_powerplay_{y}{y+1}.json')))
    a = s.groupby('gameId').powerPlayGoals_box.sum(); b = t.groupby('gameId').powerPlayGoalsFor.sum().reindex(a.index)
    print(y, 'matchs ou buts en AN reconstruits != boxscore :', int((a != b).sum()), '/', len(a), flush=True)
