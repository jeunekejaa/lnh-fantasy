"""Cartes d'equipes -> DONNEES (pas de HTML). Un JSON compact (32 equipes), lu par l'app (Cartes.gs, getTeamCard) a la demande.
Usage : python3 equipes_donnees.py [--out FICHIER]
- Reutilise EXACTEMENT les calculs de hl/fiches_v1/cartes.py (branche E) : son code est execute tel quel avec une liste
  d'equipes vide, puis on relit ses variables (A, N, RG, S, DEF, J, STD...) au lieu d'ecrire le HTML. Aucun nouveau reglage.
- Nombres a 6 decimales : l'app arrondit comme Python (moitie vers le pair), donc pas de double arrondi.
- Pre-requis : equipes_prep.py (matchs_*.parquet + classement a la date des donnees)."""
import sys, os, io, json, math, pathlib, contextlib, datetime
A_ = sys.argv[1:]; OUT = pathlib.Path(A_[A_.index('--out') + 1]) if '--out' in A_ else pathlib.Path('/home/claude/lab/cartes/equipes_2026-27.json')
CP_PY = pathlib.Path('/home/claude/hl/fiches_v1/cartes.py')
NS = {'__file__': str(CP_PY), '__name__': 'cartes_equipes'}; argv0 = sys.argv; sys.argv = [str(CP_PY), 'E']; cwd0 = os.getcwd(); os.chdir(CP_PY.parent)
with contextlib.redirect_stdout(io.StringIO()): exec(compile(CP_PY.read_text(encoding='utf-8'), str(CP_PY), 'exec'), NS)
sys.argv = argv0; os.chdir(cwd0)
pd = NS['pd']; A, N, RG, S, DEF, J, STD, INVA, EQ, AB, CP, echelle, DT, FIN = (NS[k] for k in ('A', 'N', 'RG', 'S', 'DEF', 'J', 'STD', 'INVA', 'EQ', 'AB', 'CP', 'echelle', 'DT', 'FIN'))
def rn(x):
    x = float(x); return None if math.isnan(x) else round(x, 6)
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
                   sit=sit, top=[[x.joueur, rn(x.ov), rn(x.total), int(x.pid)] for x in to.itertuples()])
def bout(c):                                                                # la meilleure et la derniere equipe (100 et 0 de l'echelle)
    h, b = A[c].idxmax(), A[c].idxmin(); return [[AB[h], EQ[AB[h]][0], rn(A[c][h])], [AB[b], EQ[AB[b]][0], rn(A[c][b])]]
META = dict(date=DT, fin=str(FIN.date()), n=len(EQS), cp=CP, ext={c: bout(c) for c in CP + ['tot']})
D = dict(v=1, fait=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), meta=META, equipes=EQS)
OUT.parent.mkdir(parents=True, exist_ok=True); s = json.dumps(D, ensure_ascii=False, separators=(',', ':')); OUT.write_text(s, encoding='utf-8')
print('equipes', len(EQS), '| octets', len(s.encode()), '| date des donnees', DT, '->', OUT)
if len(EQS) != 32: sys.exit('ECHEC : %d equipes au lieu de 32' % len(EQS))
