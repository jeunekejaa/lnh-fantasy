"""Cartes d'equipes -> DONNEES (pas de HTML). Un JSON compact (32 equipes), lu par l'app (Cartes.gs, getTeamCard) a la demande.
Usage : python3 equipes_donnees.py [--out FICHIER]
- Reutilise EXACTEMENT les calculs de hl/fiches_v1/cartes.py (branche E) : son code est execute tel quel avec une liste
  d'equipes vide, puis on relit ses variables (A, N, RG, S, DEF, J, STD...) au lieu d'ecrire le HTML. Aucun nouveau reglage.
- Nombres a 6 decimales : l'app arrondit comme Python (moitie vers le pair), donc pas de double arrondi.
- Pre-requis : equipes_prep.py (matchs_*.parquet + classement a la date des donnees)."""
import sys, os, io, json, math, time, pathlib, contextlib, datetime
A_ = sys.argv[1:]; OUT = pathlib.Path(A_[A_.index('--out') + 1]) if '--out' in A_ else pathlib.Path('/home/claude/lab/cartes/equipes_2026-27.json')
CP_PY = pathlib.Path('/home/claude/hl/fiches_v1/cartes.py')
NS = {'__file__': str(CP_PY), '__name__': 'cartes_equipes'}; argv0 = sys.argv; sys.argv = [str(CP_PY), 'E']; cwd0 = os.getcwd(); os.chdir(CP_PY.parent)
with contextlib.redirect_stdout(io.StringIO()): exec(compile(CP_PY.read_text(encoding='utf-8'), str(CP_PY), 'exec'), NS)
sys.argv = argv0; os.chdir(cwd0)
pd = NS['pd']; G, T, C6, ng, S0 = (NS[k] for k in ('G', 'T', 'C6', 'ng', 'S0')); A, N, RG, S, DEF, J, STD, INVA, EQ, AB, CP, echelle, DT, FIN = (NS[k] for k in ('A', 'N', 'RG', 'S', 'DEF', 'J', 'STD', 'INVA', 'EQ', 'AB', 'CP', 'echelle', 'DT', 'FIN'))
def rn(x):
    x = float(x); return None if math.isnan(x) else round(x, 6)
GC = pd.read_csv(CP_PY.parent.parent/'donnees_xg/gardiens_2026-27.csv', encoding='utf-8-sig').set_index('goalie')
GN = pd.read_csv(CP_PY.parent.parent/'donnees_xg/gardiens.csv', encoding='utf-8-sig').dropna(subset=['gardien']).drop_duplicates('goalie', keep='last').set_index('goalie').gardien.to_dict()
NC = pathlib.Path('/home/claude/lab/cartes/noms_gardiens.json')               # noms absents des CSV : API LNH une fois, puis cache
NCD = json.loads(NC.read_text(encoding='utf-8')) if NC.exists() else {}
def nom_g(p):
    if p in GN: return GN[p]
    if str(p) not in NCD:
        import requests
        for k in range(3):
            try:
                w = requests.get(f'https://api-web.nhle.com/v1/player/{p}/landing', timeout=10).json(); NCD[str(p)] = w['firstName']['default'] + ' ' + w['lastName']['default']; break
            except Exception: time.sleep(2 * (k + 1))
        else: return 'Gardien ' + str(p)
        NC.parent.mkdir(parents=True, exist_ok=True); NC.write_text(json.dumps(NCD, ensure_ascii=False), encoding='utf-8')
    return NCD[str(p)]
assert GC.team.isin(list(AB)).all(), 'gardiens_2026-27.csv : id d equipe inconnu'
g6 = G[G.season == S0].assign(ap=lambda z: z.goalie.map(T) * z.v)
GQ = g6.groupby(['opp', 'goalie']).agg(mj=('game', 'size'), st=('princ', 'sum'), ap=('ap', 'sum')).reset_index()
def gardiens(t):                                                            # [nom, pid, matchs, departs, part, note, rang, val, r, apport]
    L = []
    q = GQ[GQ.opp == t]; S_ = q.st.sum()                                    # part = ses departs / departs de l'equipe (1 match compte 2 departs : 1 cas)
    for x in q.itertuples():
        p = int(x.goalie); c = GC.loc[p] if p in GC.index else None
        nom = c.nom if c is not None else nom_g(p)
        L.append([nom, p, int(x.mj), int(x.st), rn(x.st / S_), rn(c.ov) if c is not None else None, int(c.rg) if c is not None else None,
                  rn(c.val if c is not None else C6.val[p]), rn(c.r if c is not None else C6.r[p]), rn(x.ap / ng[t] * 82)])
    L.sort(key=lambda z: (-z[3], -z[2], z[0])); return L
FI = {"bonne": "fiable", "moyenne": "assez fiable", "faible": "peu fiable", "hasard": "surtout du hasard"}
EQS = {}
for ab in sorted(INVA):
    if ab not in STD: continue
    t = INVA[ab]; e = EQ[ab]; r = STD[ab]; sit = []
    for k, nm, ty, fi in DEF:                                              # meme boucle que cartes.py
        z = S[S.sit == k].set_index('team')
        if t not in z.index or z.dur[t] < 20: continue
        v = (3600 * ((z.xf if ty != 'a' else 0) - (z.xa if ty != 'f' else 0)) / z.dur); v = v[z.dur >= 60 if t in z.index and z.dur[t] >= 60 else z.dur > 0]; n_ = echelle(v, pd.Series(0, v.index))[t]; z = z.loc[t]
        ok = z.dur >= 600                                                    # moins de 10 minutes : pas de note
        sit.append([nm, rn(z.dur / 60), int(round(z.bf)), int(round(z.ba)), rn(z.xf), rn(z.xa), rn(n_) if ok else None, FI[fi] if ok else 'pas assez de temps'])
    to = J[J.equipe == ab].nlargest(6, 'total')
    EQS[ab] = dict(ab=ab, n=e[0], coul=e[1], cl=int(r['leagueSequence']), mj=int(r['gamesPlayed']), f=[int(r['wins']), int(r['losses']), int(r['otLosses'])],
                   pts=int(r['points']), bp=int(r['goalsFor']), bc=int(r['goalsAgainst']),
                   ov=[rn(N.tot[t]), int(RG.tot[t]), rn(A.tot[t])],                      # note 0-100, rang sur 32, buts par 82 matchs
                   c=[[rn(N.loc[t, c]), int(RG.loc[t, c]), rn(A.loc[t, c])] for c in CP],  # meme ordre que meta.cp
                   sit=sit, top=[[x.joueur, rn(x.ov), rn(x.total), int(x.pid)] for x in to.itertuples()],
                   g=gardiens(t))
    assert abs(sum(z[9] for z in EQS[ab]['g']) - A.loc[t, 'Gardiens']) < 1e-4, ab + ' : apports des gardiens != case Gardiens'
def bout(c):                                                                # la meilleure et la derniere equipe (100 et 0 de l'echelle)
    h, b = A[c].idxmax(), A[c].idxmin(); return [[AB[h], EQ[AB[h]][0], rn(A[c][h])], [AB[b], EQ[AB[b]][0], rn(A[c][b])]]
META = dict(date=DT, fin=str(FIN.date()), n=len(EQS), cp=CP, ng=len(GC), ext={c: bout(c) for c in CP + ['tot']})
D = dict(v=1, fait=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), meta=META, equipes=EQS)
OUT.parent.mkdir(parents=True, exist_ok=True); s = json.dumps(D, ensure_ascii=False, separators=(',', ':'), allow_nan=False); OUT.write_text(s, encoding='utf-8')
print('equipes', len(EQS), '| octets', len(s.encode()), '| date des donnees', DT, '->', OUT)
if len(EQS) != 32: sys.exit('ECHEC : %d equipes au lieu de 32' % len(EQS))
