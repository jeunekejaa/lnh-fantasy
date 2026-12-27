"""Ajoute le volet FANTASY (ligue ESPN points) a une fiche joueur HTML deja faite par fiches_v1/fiche.py.
Usage : python j3_G_volet.py <fiche.html> [<fiche.html> ...] [--out DOSSIER] [--test-recrue] [--test-blesse]
- Le pid est lu dans l'adresse de la photo (assets.nhle.com/mugs/.../<pid>.png), sinon par le nom.
- Chiffres : lab/jan3/G_cartes/volet_2026-27.csv (scripts/j3_G_calc.py). Aucun nouveau reglage.
- Le fichier d'origine n'est jamais modifie : la copie va dans --out (defaut lab/jan3/G_cartes/).
- --test-recrue / --test-blesse : forcent le drapeau ou l'etat blesse (pour verifier le rendu seulement)."""
import sys, re, html, pathlib, numpy as np, pandas as pd
L = pathlib.Path('/home/claude/lab'); CSV = L / 'jan3/G_cartes/volet_2026-27.csv'
args = [a for a in sys.argv[1:]]; OUT = pathlib.Path(args[args.index('--out') + 1]) if '--out' in args else L / 'jan3/G_cartes'
TR, TB = '--test-recrue' in args, '--test-blesse' in args
FICHES = [a for i, a in enumerate(args) if a.endswith('.html') and (i == 0 or args[i - 1] != '--out')]
V = pd.read_csv(CSV, encoding='utf-8-sig')
esc = html.escape
f1 = lambda x, n=1: f'{x:.{n}f}'.replace('.', ',')
sg = lambda x, n=2: ('0,00' if abs(x) < .005 else ('+' if x > 0 else '−') + f1(abs(x), n))
ord1 = lambda r: '1er' if r == 1 else f'{r}e'
nt = lambda v: 100 if v >= 99.999 else 0 if v <= .001 else int(min(99, max(1, round(v))))
def coul(v):                                                                     # meme echelle de couleurs que la fiche : rouge - gris - bleu
    a, m, b = (184, 50, 62), (62, 68, 82), (28, 104, 204); t = (v - 50) / 50; f = b if t > 0 else a; t = min(1, abs(t) * 1.15)
    return 'rgb(%d,%d,%d)' % tuple(round(x + (y - x) * t) for x, y in zip(m, f))
cc = lambda v: coul(50 + (v - 50) * 1.45)
# note fantasy 0-100 : meme echelle que les cases (0 = dernier, 50 = moyenne, 100 = meilleur, vrais ecarts), patineurs de 20 matchs et plus, par position
REF = V[V.matchs_joues >= 20]
def note_fan(x, isD):
    s = REF[(REF.poste == 'D') == isD].strange_fp_match; m, h, b = s.mean(), s.max(), s.min()
    v = 50 + 50 * ((x - m) / (h - m) if x >= m else (x - m) / (m - b)); return float(np.clip(v, 0, 100)), int((s > x).sum()) + 1, len(s), m
STATS = [('g', 'Buts', '×3', '#4ba0ff'), ('a', 'Passes', '×2', '#9cc9ff'), ('ppp', 'Points en AN', '×0,5', '#f0803c'), ('sog', 'Tirs', '×0,2', '#7d8aa3'),
         ('hit', 'Mises en échec', '×0,2', '#c08be0'), ('blk', 'Tirs bloqués', '×0,4', '#45b58a'), ('shp', 'Points en DN', '×0,5', '#e3c35a')]
PAST = dict(solide=('SOLIDE', '#1c68cc', 'Les joueurs « solides » ont joué 91 % des matchs qui restaient (2018-2025) et 93 % cette saison (test jamais vu).'),
            moyen=('MOYEN', '#596276', 'Les joueurs « moyens » ont joué 84 % des matchs qui restaient (2018-2025) et 89 % cette saison.'),
            fragile=('FRAGILE', '#b8323e', 'Les joueurs « fragiles » ont joué 62 % des matchs qui restaient (2018-2025) et 68 % cette saison. Ce n’est jamais, à lui seul, une raison de le retirer.'))
CSS = '''.fan{grid-column:1/-1}.fan .fh{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 12px}.fan .fh h2{font-size:22px}.fan .bar{font-size:14px;color:var(--t2)}
.theo{display:inline-block;margin-top:8px;padding:4px 10px;border-radius:12px;background:#3a2f12;color:#ffd77a;font-size:14px}
.f3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:12px}.f3>div{background:#0c1019;border-radius:10px;padding:12px 12px 14px;text-align:center;min-width:0}
.f3 .gros{display:block;font-size:46px;line-height:1;font-weight:700}.f3 .u{display:block;font-size:15px;margin-top:4px}.f3 .s{display:block;color:var(--t2);font-size:14px;margin-top:6px;line-height:1.3}
.nfan{display:inline-block;border-radius:8px;padding:3px 9px;font-size:20px;font-weight:700;margin-top:8px}.pas{display:inline-block;border-radius:12px;padding:3px 12px;font-weight:700;font-size:15px;margin-top:8px;letter-spacing:.04em}
.mrail{position:relative;height:10px;background:#1b2333;border-radius:5px;margin:12px 4px 4px}.mrail i{position:absolute;top:0;height:10px;border-radius:5px;background:#2a5f9e}.mrail b{position:absolute;top:-4px;width:4px;height:18px;margin-left:-2px;background:#fff;border-radius:2px}
.mech{display:flex;justify-content:space-between;font-size:13px;color:var(--t2);padding:0 2px}
.fan h3{font-size:18px;margin:20px 0 4px;font-weight:600}.pnt{margin-top:6px}.pn{display:grid;grid-template-columns:minmax(0,1fr) 150px 64px;gap:12px;align-items:center;padding:7px 0;border-top:1px solid var(--l)}
.pn span{font-size:15px}.pn span small{display:block;color:var(--t2);font-size:14px;margin-top:2px;line-height:1.3}.pn>b{text-align:right;font-size:18px}.pn.et>b{font-size:22px}.pn.et span{font-weight:600}.pn.fin{border-top:2px solid var(--b)}
.pn .ax0{position:relative;height:12px;background:linear-gradient(90deg,transparent calc(50% - 1px),var(--t2) calc(50% - 1px),var(--t2) calc(50% + 1px),transparent calc(50% + 1px))}.pn .ax0 i{position:absolute;top:0;height:12px;border-radius:3px}
.pn .lv{height:12px;background:#1b2333;border-radius:3px;overflow:hidden}.pn .lv i{display:block;height:12px;background:#56627a;border-radius:3px}.pn.fin .lv i{background:var(--b)}
.stk{display:flex;height:22px;border-radius:6px;overflow:hidden;margin-top:10px}.stk i{display:block;height:22px}.lgf{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:4px 14px;margin-top:8px;font-size:14px;color:#cbd2de}.lgf i{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:6px}.lgf b{color:var(--t)}
.eqf{margin-top:14px;background:#0c1019;border-radius:10px;padding:10px 14px}.eqf summary{font-size:16px}.eqf ol{margin:8px 0 0;padding-left:20px}.eqf li{margin:6px 0;color:#cbd2de;font-size:15px}.eqf li b{color:var(--t)}.eqf p{font-size:15px}
@media(max-width:820px){.f3{grid-template-columns:minmax(0,1fr)}.pn{grid-template-columns:minmax(0,1fr) 90px 56px;gap:8px}.f3 .gros{font-size:40px}}'''
def volet(v):
    D1 = v.poste == 'D'; gr = 'défenseurs' if D1 else 'attaquants'; x = v.strange_fp_match; nf, rg, N, moy = note_fan(x, D1)
    theo = bool(v.theorique) or TR; act = (v.actif == 'oui') and not TB
    h = '<div class="bl fan" id="fantasy"><div class="fh"><h2>Fantasy : notre ligue ESPN à points</h2><span class="bar">But 3 · passe 2 · point en AN 0,5 · point en DN 0,5 · tir 0,2 · mise en échec 0,2 · tir bloqué 0,4</span></div>'
    if theo: h += '<span class="theo" tabindex="0" data-t="Recrue : sa projection vient encore surtout de ce qu’on attendait avant la saison. Pour ces joueurs, l’erreur typique est de 15 à 33 % plus grande que pour un vétéran projeté au même niveau. Ça ne change ni son classement ni nos conseils.">🧪 Projection encore théorique</span>'
    # --- 3 tuiles
    h += '<div class="f3">'
    h += (f'<div tabindex="0" data-t="Ce que Doctor Strange prévoit qu’il fera en moyenne à chaque match d’ici la fin de la saison. La note met ce chiffre de 0 à 100 : 100 = le meilleur des {gr} de 20 matchs et plus, 50 = la moyenne ({f1(moy, 2)}), 0 = le dernier.">'
          f'<span class="gros">{f1(x, 2)}</span><span class="u">FP par match prévus</span><span class="nfan" style="background:{cc(nf)}">Note fantasy {nt(nf)}</span><span class="s">{ord1(rg)} sur {N} {gr}. Cette saison : {f1(v.fp_match_saison, 2)} par match.</span></div>')
    if act:
        R = int(v.R); ma = v.matchs_attendus; p10, p50, p90 = v.p10, v.p50, v.p90; mx = max(p90 * 1.08, 1); X = lambda a: 100 * a / mx
        h += (f'<div tabindex="0" data-t="Matchs attendus × FP par match. 8 chances sur 10 de finir entre {p10:.0f} et {p90:.0f} FP d’ici la fin. Il en a déjà {v.tot_saison:.0f} cette saison.">'
              f'<span class="gros">{p50:.0f}</span><span class="u">FP d’ici la fin</span><div class="mrail"><i style="left:{X(p10):.1f}%;width:{X(p90 - p10):.1f}%"></i><b style="left:{X(p50):.1f}%"></b></div>'
              f'<div class="mech"><span>{p10:.0f}</span><span>8 chances sur 10</span><span>{p90:.0f}</span></div><span class="s">Déjà {v.tot_saison:.0f} FP en {int(v.matchs_joues)} matchs. Saison complète : environ {v.tot_saison + p50:.0f}.</span></div>')
        pl = PAST[v.pastille]
        h += (f'<div tabindex="0" data-t="{esc(pl[2])} Les absences comptent toutes les causes : blessure, retiré de l’alignement, ligue mineure.">'
              f'<span class="gros">{ma:.0f}</span><span class="u">matchs attendus sur {R}</span><span class="pas" style="background:{pl[1]}">{pl[0]}</span>'
              f'<span class="s">{100 * v.pd_D:.0f} % de chances de jouer au moins 90 % des matchs qui restent à son équipe.</span></div>')
    else:
        st = v.espn_statut if isinstance(v.espn_statut, str) else 'absent depuis plusieurs matchs'
        h += (f'<div style="grid-column:span 2;text-align:left"><span class="u"><b>Blessé ou absent</b> ({esc(st)}).</span><span class="s">On ne calcule ni le total d’ici la fin ni la pastille : '
              'le modèle de durabilité ne vaut que pour un joueur qui joue. Le FP par match dit ce qu’il ferait à son retour. Aucun conseil n’est donné pour un blessé.</span></div>')
    h += '</div>'
    # --- le pont : de l'avant-saison au chiffre final
    o = [('Avant la saison', v.base_v71_fp_match, 'Ce qu’on attendait de lui en septembre (modèle v7.1) : ses saisons passées, son âge et son rôle.'),
         ('Sa saison', v.fp_match_saison, f'Ce qu’il produit vraiment cette année, en {int(v.matchs_joues)} matchs.'),
         ('Le mélange des deux', v.formule_strange, 'Chaque stat a son dosage : les tirs et les mises en échec deviennent fiables en quelques matchs, les buts et les passes en 40 à 60 matchs. Les matchs récents comptent plus.')]
    rk = v.rk5; ipp, ipc = v.ipp, v.ipp_car; n = int(v.matchs_joues)
    cr = [('Ajustement du mélange', v.s_contexte, 'Appris sur 8 saisons : quand la saison et l’avant-saison s’écartent, le vrai résultat tombe un peu à côté du mélange.'),
          ('Buts attendus', v.s_xG, f'Lui : {sg(v.fin * n, 1)} but{"s" if abs(v.fin * n) >= 2 else ""} par rapport à ses chances. Son équipe, avec lui sur la glace : {sg(v.onl * n, 1)}. Au-dessus des chances, ça redescend souvent.'),
          ('Chance sur les points', v.s_chance, (f'Il a un point sur {100 * ipp:.0f} % des buts de son équipe quand il est sur la glace, contre {100 * ipc:.0f} % en carrière. Un écart se corrige souvent.' if pd.notna(ipp) and pd.notna(ipc) else 'Pas assez de carrière pour comparer : effet presque nul.')),
          ('Mérite', v.s_merite, 'Son temps de glace comparé à sa production, dans son équipe.'),
          ('Confiance de l’entraîneur', v.s_confiance, (f'Son rang de temps de glace chez les {gr} de son équipe, sur ses 5 derniers matchs : {f1(rk, 1).replace(",0", "")}. Plus il joue, plus il produit.' if pd.notna(rk) else 'Pas assez de matchs récents pour le mesurer.'))]
    M = max(o[0][1], o[1][1], x, 1) * 1.05; mc = max(.3, max(abs(c[1]) for c in cr))
    h += '<h3>D’où vient ce chiffre</h3><div class="pnt">'
    for a, val, t in o: h += f'<div class="pn et"><span>{a}<small>{esc(t)}</small></span><div class="lv"><i style="width:{100 * val / M:.1f}%"></i></div><b>{f1(val, 2)}</b></div>'
    for a, val, t in cr: h += f'<div class="pn"><span>{a}<small>{esc(t)}</small></span><div class="ax0"><i class="{"pos" if val >= 0 else "neg"}" style="{"left" if val >= 0 else "right"}:50%;width:{50 * abs(val) / mc:.1f}%"></i></div><b>{sg(val)}</b></div>'
    h += f'<div class="pn et fin"><span>Doctor Strange<small>Le mélange plus les cinq corrections. C’est le chiffre du haut.</small></span><div class="lv"><i style="width:{100 * x / M:.1f}%"></i></div><b>{f1(x, 2)}</b></div></div>'
    d = v.strange_fp_match - v.xavier_fp_match
    h += (f'<p class="nb"><b>Et Xavier ?</b> Le modèle de l’app prévoit {f1(v.xavier_fp_match, 2)} ({sg(d)}). Sur cette saison, les deux sont à égalité : erreur de 0,3956 contre 0,3950 FP par match (1 168 cas). '
          'Sur 2018-2025, Strange était devant 6 saisons sur 8. Les deux battent nettement la formule brute de l’app (0,4042).</p>')
    # --- d'ou viennent ses FP, stat par stat
    pc = {k: v['pc_' + k] for k, *_ in STATS}; tot = sum(pc.values())
    h += '<h3>D’où viennent ses FP</h3><p class="pq">Le mélange, stat par stat, en FP par match. Utile pour comparer deux joueurs au même total : les buts varient plus d’un match à l’autre que les tirs ou les mises en échec.</p>'
    h += '<div class="stk" role="img" aria-label="Répartition des FP par stat">' + ''.join(f'<i style="width:{100 * pc[k] / tot:.2f}%;background:{c}" tabindex="0" data-t="{a} : {f1(pc[k], 2)} FP par match ({100 * pc[k] / tot:.0f} %)."></i>' for k, a, w, c in STATS if pc[k] > 0) + '</div>'
    h += '<div class="lgf">' + ''.join(f'<span><i style="background:{c}"></i>{a} {w} : <b>{f1(pc[k], 2)}</b></span>' for k, a, w, c in STATS) + '</div>'
    # --- equation lisible d'avant-saison
    if pd.notna(v.get('pred_fp')):
        pct = v.pred_g / v.pred_sog if v.pred_sog > 0 else np.nan
        h += ('<details class="eqf"><summary>L’équation d’avant-saison, en mots</summary><p class="pq">On écrit chaque stat comme on la compterait au hockey, avec ses 3 dernières saisons ramenées vers la moyenne de sa position, puis l’âge.</p><ol>'
              f'<li><b>Minutes :</b> {f1(v.T_hat, 1)} par match.</li>'
              f'<li><b>Tirs :</b> minutes × son rythme de tirs = <b>{f1(v.pred_sog, 2)}</b> par match.</li>'
              f'<li><b>Buts :</b> tirs × % de tir prévu ({f1(100 * pct, 1)} %) = <b>{f1(v.pred_g, 2)}</b> par match.</li>'
              f'<li><b>Points en AN :</b> sa part du temps d’AN de son équipe ({100 * v.P_hat:.0f} %) × son rendement = <b>{f1(v.pred_ppp, 2)}</b>.</li>'
              f'<li><b>Passes :</b> 0,79 × ses points en AN + minutes × son rythme de passes à forces égales = <b>{f1(v.pred_a, 2)}</b>.</li>'
              f'<li><b>Le reste :</b> minutes × rythme. Mises en échec {f1(v.pred_hit, 2)}, tirs bloqués {f1(v.pred_blk, 2)}, points en DN {f1(v.pred_shp, 2)}.</li>'
              f'<li><b>Total :</b> 3 × {f1(v.pred_g, 2)} + 2 × {f1(v.pred_a, 2)} + 0,5 × {f1(v.pred_ppp, 2)} + 0,5 × {f1(v.pred_shp, 2)} + 0,2 × {f1(v.pred_sog, 2)} + 0,2 × {f1(v.pred_hit, 2)} + 0,4 × {f1(v.pred_blk, 2)} = <b>{f1(v.pred_fp, 2)} FP par match</b>.</li></ol>'
              f'<p class="nb"><b>Pourquoi deux chiffres d’avant-saison ?</b> Strange part de v7.1 ({f1(v.base_v71_fp_match, 2)}). L’équation ({f1(v.pred_fp, 2)}) est la version qu’on peut lire : '
              'sur 2016-2025, elle se trompe de 0,327 FP par match contre 0,329 pour v7.1 (égalité), et la moyenne des deux fait mieux (0,324). Point faible : les recrues sans passé dans la LNH.</p></details>')
    h += ('<p class="nb"><b>Preuves :</b> total d’ici la fin = matchs attendus × FP par match. Sur 2018-2025, ça se trompe de 21,3 FP en moyenne, contre 26,5 si on suppose qu’il joue tous les matchs. '
          'La bande vise 8 chances sur 10 et tombe juste 82 % du temps (2019-2025), recrues comprises. Sur cette saison (jamais vue), les matchs attendus font encore mieux que la version sans durabilité. '
          'Rien ici n’est branché dans l’app avant l’audit du 3 janvier.</p></div>')
    return h
for f in FICHES:
    p = pathlib.Path(f); s = p.read_text(encoding='utf-8')
    m = re.search(r'assets\.nhle\.com/mugs/nhl/\d+/\w+/(\d+)\.png', s); pid = int(m.group(1)) if m else None
    r = V[V.pid == pid] if pid else V[V.nom == re.search(r'<title>(.*?) ·', s).group(1)]
    if r.empty: print('pas de projection fantasy pour', p.name); continue
    s = re.sub(r'<div class="bl fan" id="fantasy">.*?(?=<div class="deux">)', '', s, flags=re.S)       # idempotent
    s = s.replace('</style>', CSS + '</style>', 1) if '.fan{' not in s else s
    assert '<div class="deux">' in s, 'point d’insertion introuvable'
    s = s.replace('<div class="deux">', volet(r.iloc[0]) + ' <div class="deux">', 1)
    OUT.mkdir(parents=True, exist_ok=True); o = OUT / (p.stem + ('_test_recrue' if TR else '') + ('_test_blesse' if TB else '') + '.html'); o.write_text(s, encoding='utf-8'); print('ecrit', o)
