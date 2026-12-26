"""Dictionnaire des joueurs : relie les identifiants HockeyTech (AHL, OHL, WHL, LHJMQ) aux identifiants LNH par nom + date de naissance,
puis valide les liens en comparant les statistiques de chaque saison avec celles que la LNH a enregistrées pour le même joueur."""
import json, glob, re, unicodedata, numpy as np, pandas as pd
def nk(s): s = unicodedata.normalize('NFD', str(s or '')).encode('ascii', 'ignore').decode().lower(); return re.sub(r'[^a-z]', '', s)
LG = {'ahl': 'AHL', 'ohl': 'OHL', 'whl': 'WHL', 'lhjmq': 'QMJHL'}
ros, st = [], []
for lg in LG:
    for f in glob.glob(f'/home/claude/lab/prospects/ht/{lg}/*.json'):
        d = json.load(open(f)); y = d['year']
        ros += [dict(lg=LG[lg], year=y, hid=r['player_id'], fn=r['first_name'], ln=r['last_name'], bd=(r['birthdate'] or '')[:10], pos=r['position']) for r in d['roster']]
        st += [dict(lg=LG[lg], year=y, hid=str(r.get('player_id')), gp=int(r.get('games_played') or 0), g=int(r.get('goals') or 0), a=int(r.get('assists') or 0),
                    sog=int(r.get('shots') or 0) if str(r.get('shots') or '').isdigit() else np.nan, ppg=int(r.get('power_play_goals') or 0)) for r in d['stats']]
R = pd.DataFrame(ros); S = pd.DataFrame(st)
P = R.drop_duplicates(['lg', 'hid']).copy(); P['bd_ok'] = P.bd.str.match(r'^(19|20)\d\d-\d\d-\d\d$') & ~P.bd.str.startswith('1900')
print('fiches HockeyTech (ligue × joueur) :', len(P), '· avec date de naissance valide :', round(P.bd_ok.mean(), 3))
print(P.groupby('lg').bd_ok.agg(['size', 'mean']).round(3).to_string())
N = []; tot = []
for f in glob.glob('/home/claude/lab/prospects/nhl/*.json'):
    d = json.load(open(f)); fn = (d.get('firstName') or {}).get('default', ''); ln = (d.get('lastName') or {}).get('default', '')
    N.append(dict(pid=d['playerId'], fn=fn, ln=ln, bd=d.get('birthDate') or '', drafted=bool(d.get('draftDetails'))))
    for r in d.get('seasonTotals', []):
        if r.get('gameTypeId') == 2 and r.get('leagueAbbrev') in LG.values():
            tot.append(dict(pid=d['playerId'], lg=r['leagueAbbrev'], year=int(str(r['season'])[:4]), gp=r.get('gamesPlayed', 0), g=r.get('goals', 0), a=r.get('assists', 0)))
N = pd.DataFrame(N); T = pd.DataFrame(tot).groupby(['pid', 'lg', 'year'], as_index=False)[['gp', 'g', 'a']].sum()
print('\nfiches LNH :', len(N), '(repêchés', int(N.drafted.sum()), ')')
N['k_ln'] = N.ln.map(nk); N['k_fn'] = N.fn.map(nk); P['k_ln'] = P.ln.map(nk); P['k_fn'] = P.fn.map(nk)
M = P[P.bd_ok].merge(N, left_on=['k_ln', 'bd'], right_on=['k_ln', 'bd'], suffixes=('', '_n'))
M['fn_ok'] = [a[:3] == b[:3] or a in b or b in a for a, b in zip(M.k_fn, M.k_fn_n)]
amb = M.groupby(['lg', 'hid']).pid.nunique(); print('liens nom + naissance :', len(M), '· ambigus (plusieurs LNH pour une fiche) :', int((amb > 1).sum()), '· prénom différent :', int((~M.fn_ok).sum()))
L = M[M.fn_ok].drop_duplicates(['lg', 'hid'])[['lg', 'hid', 'pid']]
dup = L.groupby(['lg', 'pid']).hid.nunique(); print('identifiants LNH reliés à 2 fiches ou plus dans la même ligue :', int((dup > 1).sum()))
# validation : statistiques de la ligue (HockeyTech) contre celles enregistrées par la LNH, même joueur, même saison
S2 = S.groupby(['lg', 'hid', 'year'], as_index=False)[['gp', 'g', 'a']].sum()
V = S2.merge(L, on=['lg', 'hid']).merge(T, on=['pid', 'lg', 'year'], suffixes=('_ht', '_nhl'))
print(f'\nsaisons comparables (relié dans les deux sources) : {len(V)}')
print(f'  matchs identiques {(V.gp_ht == V.gp_nhl).mean():.1%} · à ±2 {((V.gp_ht - V.gp_nhl).abs() <= 2).mean():.1%} · points identiques {((V.g_ht + V.a_ht) == (V.g_nhl + V.a_nhl)).mean():.1%} · à ±2 {(((V.g_ht + V.a_ht) - (V.g_nhl + V.a_nhl)).abs() <= 2).mean():.1%}')
bad = V[((V.g_ht + V.a_ht) - (V.g_nhl + V.a_nhl)).abs() > 10]; print('  écarts graves (> 10 points) :', len(bad))
# couverture : saisons AHL/LCH que la LNH connaît pour ses joueurs, retrouvées dans HockeyTech
yrs = {lg: (S[S.lg == lg].year.min(), S[S.lg == lg].year.max()) for lg in LG.values()}
Tc = T[[yrs[l][0] <= y <= yrs[l][1] for l, y in zip(T.lg, T.year)]]
hit = Tc.merge(L, on=['pid', 'lg']).merge(S2, on=['lg', 'hid', 'year'])
print(f'  saisons LNH-connues retrouvées dans HockeyTech : {len(hit.drop_duplicates(["pid","lg","year"]))}/{len(Tc)} = {len(hit.drop_duplicates(["pid","lg","year"]))/len(Tc):.1%}')
print('  par ligue :', {l: f'{len(hit[hit.lg==l].drop_duplicates(["pid","year"]))/max(len(Tc[Tc.lg==l]),1):.1%}' for l in LG.values()})
# l'univers gagné : joueurs jamais reliés à la LNH (ni repêchés ni joueurs de la LNH)
U = P[P.bd_ok].merge(L, on=['lg', 'hid'], how='left')
person = U.assign(key=lambda d: d.k_ln + '|' + d.bd).groupby('key').agg(pid=('pid', 'max'), lgs=('lg', lambda x: ','.join(sorted(set(x)))))
print(f'\npersonnes distinctes (nom + naissance, toutes ligues) : {len(person)} · reliées à un identifiant LNH : {person.pid.notna().sum()} · jamais LNH ni repêchées : {person.pid.isna().sum()}')
print('  dont passées par 2 ligues ou plus (ex. LCH → AHL) :', int((person.lgs.str.count(',') >= 1).sum()))
L.to_pickle('/home/claude/lab/prospects/links.pkl'); P.to_pickle('/home/claude/lab/prospects/ht_players.pkl'); S.to_pickle('/home/claude/lab/prospects/ht_stats.pkl'); N.to_pickle('/home/claude/lab/prospects/nhl_players.pkl'); T.to_pickle('/home/claude/lab/prospects/nhl_minor_totals.pkl')
if len(bad): print(bad.head(8).to_string())
