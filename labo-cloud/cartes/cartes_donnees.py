"""Cartes de joueurs -> DONNEES (pas de HTML). Une ligne par joueur dans un JSON compact, lu par l'app (Cartes.gs) a la demande.
Usage : python3 cartes_donnees.py [--out FICHIER] [pid ...]     (sans pid : tous les patineurs de cases_2026-27.csv + volet actifs)
- Reutilise EXACTEMENT les calculs de hl/fiches_v1/fiche.py : son code est execute tel quel, sauf que fiche() rend ses variables
  au lieu d'ecrire le HTML (memes nombres que la fiche, par construction). Aucun nouveau reglage.
- Volet fantasy : memes fonctions que /home/claude/scripts/j3_G_volet.py (note_fan, PAST) sur le meme CSV.
- Photo/numero : cache /home/claude/lab/cartes/landing (cartes_naissances.py), donc aucun appel reseau ici.
- Date de naissance manquante -> age = null (jamais 0). Joueur rate -> liste 'rates' avec la raison.
- Champ ajoute (29 dec.) : cases.defense.hs = [note 0-100, rang, nb du groupe], note « talent hors systeme » lue telle quelle dans
  defense_3ans/note_hors_systeme_2026-27.csv (hors_systeme_2026.py). Joueur absent du CSV -> pas de champ hs (jamais 0). Rien d'enleve."""
import sys, os, json, re, math, pathlib, runpy, importlib.util, traceback, datetime
ICI = pathlib.Path(__file__).resolve().parent; A = sys.argv[1:]; OUT = pathlib.Path(A[A.index('--out') + 1]) if '--out' in A else pathlib.Path('/home/claude/lab/cartes/cartes_2026-27.json')
ARGP = [int(x) for i, x in enumerate(A) if x.isdigit() and (i == 0 or A[i - 1] != '--out')]
FICHE = pathlib.Path('/home/claude/hl/fiches_v1/fiche.py'); LAND = pathlib.Path('/home/claude/lab/cartes/landing')
src = FICHE.read_text(encoding='utf-8')
# 3 retouches de lecture seule (le fichier d'origine n'est pas modifie) :
src = src.replace('PIDS=[int(x) for x in sys.argv[1:]]', 'PIDS=[]')
old_b = "b=pd.Timestamp(json.loads((R/f'donnees/bios3/{pid}.json').read_text()).get('b')); age=FIN.year-b.year-((FIN.month,FIN.day)<(b.month,b.day));"
assert old_b in src; src = src.replace(old_b, "_bf=R/f'donnees/bios3/{pid}.json'; b=pd.Timestamp(json.loads(_bf.read_text()).get('b')) if _bf.exists() else None; age=None if b is None else FIN.year-b.year-((FIN.month,FIN.day)<(b.month,b.day));")
old_o = "    o=(ICI/'modele.html').read_text(encoding='utf-8')"; assert old_o in src; src = src.replace(old_o, "    return locals()")
assert src.rstrip().endswith('for x in PIDS: fiche(x)')
import requests
class _R:
    def __init__(s, d): s.d = d
    def json(s): return s.d
def _get(url, **k):                                                                # landing depuis le cache local (cartes_naissances.py)
    m = re.search(r'/player/(\d+)/landing', url); f = LAND / f'{m.group(1)}.json' if m else None
    if f is None or not f.exists(): raise IOError('landing absent du cache')
    return _R(json.loads(f.read_text()))
requests.get = _get
NS = {'__file__': str(FICHE), '__name__': 'fiche_donnees'}; argv0 = sys.argv; sys.argv = [str(FICHE)]; os.chdir(FICHE.parent)
exec(compile(src, str(FICHE), 'exec'), NS)
spec = importlib.util.spec_from_file_location('volet', '/home/claude/scripts/j3_G_volet.py'); sys.argv = ['j3_G_volet.py']; VO = importlib.util.module_from_spec(spec); spec.loader.exec_module(VO); sys.argv = argv0
pd, np = NS['pd'], NS['np']; Q, S0, CAS, EXP, DF2, VG, CSV, FD, CTX, NB, J = (NS[k] for k in ('Q', 'S0', 'CAS', 'EXP', 'DF2', 'VG', 'CSV', 'FD', 'CTX', 'NB', 'J'))
V = VO.V
HS = pd.read_csv(ICI / 'defense_3ans' / 'note_hors_systeme_2026-27.csv', encoding='utf-8-sig').set_index('pid')   # note hors systeme (defense)
def rn(x, n=None):                                                                 # 6 decimales partout : l'app arrondit comme Python (pas de double arrondi)
    if x is None: return None
    try: x = float(x)
    except Exception: return x
    return None if math.isnan(x) else round(x, 6)
# ---------------- meta : tout ce qui est commun a tous les joueurs (une seule fois) ----------------
def hist(T, k):
    h = np.histogram(T[k].clip(0, 99.99), bins=np.arange(0, 101, 5))[0]; return [int(x) for x in h], T.loc[T[k].idxmax()].joueur, T.loc[T[k].idxmin()].joueur
meta = dict(date=NS['djour'], saison=S0, nb={str(k): int(v) for k, v in NB.items()}, ng={str(d): int((VG.isD == d).sum()) for d in (0, 1)}, cases={}, hist={}, best={}, fd=[[k, a, p] for k, a, p, _ in FD],
            fdm={k: [[c, l, de] for c, l, de, _ in M] for k, a, p, M in FD if M}, dpart=DF2['part'], ctx=[list(x) for x in CTX], cible=NS['CIBLE'], patin=NS['PATIN'],
            compo={k: list(v) for k, v in NS['COMPO'].items()}, past={k: list(v) for k, v in VO.PAST.items()}, fan_moy={}, fan_n={})
for d in (0, 1):
    T = CSV[CSV.isD == d]
    for k, _, _ in CTX: meta['hist'][f'{k}{d}'] = hist(T, k)
    T = VG[VG.isD == d]
    for k in ('ov', 'ov_att', 'ov_def'): meta['hist'][f'{k}{d}'] = hist(T, k)
    for tot in ('total', 'attaque', 'defense'): b = T.loc[T[tot].idxmax()]; meta['best'][f'{tot}{d}'] = [b.joueur, rn(b[tot], 3), int(b.pid)]
    s = VO.REF[(VO.REF.poste == 'D') == bool(d)].strange_fp_match; meta['fan_moy'][str(d)] = rn(s.mean(), 4); meta['fan_n'][str(d)] = int(len(s))
DLAB = {}
for k, _, _ in CTX:
    if k == 'defense': continue
    for d in (0, 1):
        ex = next(str(int(x)) for x in CSV[CSV.isD == d].pid if str(int(x)) in CAS)
        det = CAS[ex][k]['det']; DLAB[f'{k}{d}'] = [x[0] for x in det]
        meta['cases'][f'{k}{d}'] = dict(fam=EXP['cases'][f'{k}{d}'], lab=DLAB[f'{k}{d}'], de=[x[4] for x in det], w=[x[3] for x in det], nul=CAS[ex][k]['nul'])
# ---------------- un joueur ----------------
def joueur(pid):
    L = NS['fiche'](pid); q, c, p, vg, cs, F, isD = L['q'], L['c'], L['p'], L['vg'], L['cs'], L['F'], int(L['q'].isD); lo, mi, hi = L['lo'], L['mi'], L['hi']
    ej = EXP['joueurs'][str(pid)]; r = dict(i=int(pid), n=NS['nom'][pid], eq=c.equipe, num=F['NUM'] if F['NUM'] != '' else None, ph=F['PHOTO'] or None, pos=c.pos, age=None if F['AGE'] is None else int(F['AGE']), d=isD,
        mj=int(c.mj), b=int(c.B), a=int(c.A1 + c.A2), gl=F['GL'])
    rgv = NS['rgv']
    r['ov'] = dict(n=[rn(vg.ov), rn(vg.ov_att), rn(vg.ov_def)], rg=int(vg.rang), r=[int(rgv(x, pid, vg.isD)) for x in ('total', 'attaque', 'defense')], t=[rn(vg[x], 3) for x in ('total', 'attaque', 'defense')],
                   c={x: [rn(vg[x], 3), int(rgv(x, pid, vg.isD))] for x in ('jo', 'finition', 'an', 'jd', 'dn', 'pun')})
    rk_tal = int(((Q.season == S0) & (Q.isD == q.isD) & (Q.tal > q.tal)).sum()) + 1
    r['tal'] = dict(c=rn(q.c_tal), rt=rn(q.r_tal), rp=rn(q.r_pts), rg=rk_tal, cache=rn(q.r_cache, 1))
    cases = {}
    for k, a, _ in CTX:
        e = ej[k]; o = dict(n=rn(cs[k]['note']), rg=int(e['rang']), nn=int(e['n']))
        if k == 'defense':
            j = DF2['joueurs'][str(pid)]; o.update(rg=int(j['rang']), nn=int(j['n']), ef={x: rn(v, 1) for x, v in j['effet'].items()}, mes={x: [rn(v[0], 2), rn(v[1], 2)] for x, v in j['mes'].items()})
            if pid in HS.index: h = HS.loc[pid]; o['hs'] = [rn(h.note_hors_sys), int(h.rang_hors_sys), int(h.n_groupe)]
        else:
            S = {x[0]: x for x in cs[k]['det']}; LB = DLAB[f'{k}{isD}']; assert [S[l][3] for l in LB] == meta['cases'][f'{k}{isD}']['w'] and cs[k]['nul'] == meta['cases'][f'{k}{isD}']['nul'], 'case differente du modele commun'
            o.update(v=e['vrai'], up=[LB.index(x) for x in e['monte']], dn=[LB.index(x) for x in e['baisse']], det=[[S[l][1], rn(S[l][2], 1)] for l in LB])
            pde = {str(i): S[l][4] for i, l in enumerate(LB) if S[l][4] != meta['cases'][f'{k}{isD}']['de'][i]}   # description propre au joueur (ex. sa finition en carriere)
            if pde: o['de'] = pde
        cases[k] = o
    r['cases'] = cases; r['adv'] = [rn(q.c_i_qopp), rn(q.r_i_qopp, 1)]
    r['proj'] = [rn(p[x], 2) for x in ('buts', 'B_bas', 'B_prevu', 'B_haut', 'points', 'PTS_bas', 'PTS_prevu', 'PTS_haut', 'P_40', 'P_50', 'P_100pts')]
    h = Q[(Q.pid == pid) & Q.r_tal.notna()].sort_values('season').tail(6); r['hl'] = [[int(s), rn(a), rn(b)] for s, a, b in zip(h.season, h.c_tal, h.c_pts)]
    jj = L['j']; jj = jj[jj.mj >= 20].tail(6); r['hb'] = [[int(x.season), int(x.mj), rn(x.B_filet_garde, 1), rn(x.ixG, 2)] for x in jj.itertuples()]
    r['jum'] = dict(q=[rn(84 * lo, 1), rn(84 * mi, 1), rn(84 * hi, 1)], nj=int(L['nj']), t=[[a, s, rn(u, 3), rn(v, 3)] for a, s, u, v in L['T']])
    v = V[V.pid == pid]
    if len(v):
        v = v.iloc[0]; nf, rg, N, moy = VO.note_fan(v.strange_fp_match, v.poste == 'D')
        r['fan'] = dict(x=rn(v.strange_fp_match, 3), nf=rn(nf, 1), rg=int(rg), N=int(N), sai=rn(v.fp_match_saison, 3), theo=bool(v.theorique), act=v.actif == 'oui', R=int(v.R), ma=rn(v.matchs_attendus, 1),
            p=[rn(v.p10, 1), rn(v.p50, 1), rn(v.p90, 1)], tot=rn(v.tot_saison, 1), mjv=int(v.matchs_joues), past=v.pastille if isinstance(v.pastille, str) else None, pd=rn(v.pd_D, 3),
            st=v.espn_statut if isinstance(v.espn_statut, str) else None, base=rn(v.base_v71_fp_match, 3), mel=rn(v.formule_strange, 3),
            s=[rn(v[x], 3) for x in ('s_contexte', 's_xG', 's_chance', 's_merite', 's_confiance')], fin=rn(v.fin, 4), onl=rn(v.onl, 4), ipp=rn(v.ipp, 3), ipc=rn(v.ipp_car, 3), rk5=rn(v.rk5, 1),
            xav=rn(v.xavier_fp_match, 3), pc=[rn(v['pc_' + k], 3) for k, *_ in VO.STATS])
    return r
if __name__ == '__main__':
    if ARGP: PIDS = ARGP
    else: PIDS = sorted(set(int(x) for x in CSV.pid) | set(int(x) for x in V[V.actif == 'oui'].pid))
    Jo, rates = {}, {}
    for i, pid in enumerate(PIDS):
        if not ((Q.season == S0) & (Q.pid == pid)).any():
            mj = V.loc[V.pid == pid, 'matchs_joues']; rates[str(pid)] = f"moins de 20 matchs dans les données du modèle (arrêtées au {NS['djour']}) : la carte ne vaut que pour 20 matchs et plus" + (f' ; {int(mj.iloc[0])} matchs dans le volet fantasy' if len(mj) else ''); continue
        try: Jo[str(pid)] = joueur(pid)
        except Exception as e: rates[str(pid)] = f'{type(e).__name__}: {e}'; traceback.print_exc()
        if i % 50 == 0: print(i, len(PIDS), flush=True)
    noms = {}
    for p, r in Jo.items(): noms.setdefault(re.sub(r'[^a-z]', '', __import__('unicodedata').normalize('NFKD', r['n']).encode('ascii', 'ignore').decode().lower()), []).append(int(p))
    nomr = {}
    for p in rates: m = V.loc[V.pid == int(p), 'nom']; nomr[p] = m.iloc[0] if len(m) else None
    out = dict(v=1, fait=datetime.date.today().isoformat(), meta=meta, noms=noms, joueurs=Jo, rates={p: [nomr[p], x] for p, x in rates.items()})
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('ecrit', OUT, OUT.stat().st_size, 'octets ;', len(Jo), 'joueurs ;', len(rates), 'rates ;', sum(1 for r in Jo.values() if r['age'] is None), 'sans age')
