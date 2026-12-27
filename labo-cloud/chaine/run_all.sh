#!/usr/bin/env bash
# Chaine complete du labo cloud (reconstruction du 26 dec. 2026). Voir CHAINE.md.
# Usage : bash run_all.sh [ETAPE_DEBUT] [ETAPE_FIN]      ex. : bash run_all.sh 11 15
# Reprise : une etape dont les sorties existent est sautee (FORCE=1 pour tout refaire ; les scripts xG reprennent aussi annee par annee).
# Controles : chaque etape verifie ses entrees avant de partir et ses sorties apres ; arret a la premiere erreur (journal dans $LAB/chaine_logs/).
# Variables : LAB (defaut /home/claude/lab), XG_THREADS (2), NP (processus pour build.py, 2), FORCE, FORCE_FINAL, XG_PROD (v4|mp).
set -u -o pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; export LAB="${LAB:-/home/claude/lab}"; TRONC="${TRONC:-/home/claude/lnh-fantasy/hockey-lab/scripts}"
export XG_THREADS="${XG_THREADS:-2}"; NP="${NP:-2}"; DEB="${1:-0}"; FIN="${2:-99}"; LOG="$LAB/chaine_logs"; mkdir -p "$LOG"
# CORRECTION AUDIT 27 dec. (audit/v71) : scikit-learn EPINGLE a 1.8.0 (l'ancienne chaine tournait en <= 1.8 ; 1.9 change v7.1 : |dv7c| moyen 0,022, max 0,245).
# Python de la chaine = venv $SK_VENV (paquets du systeme + scikit-learn==1.8.0), cree a l'etape 0 s'il manque. OMP_NUM_THREADS=1 : un seul fil (2 coeurs partages).
SK_VER=1.8.0; SK_VENV="${SK_VENV:-/tmp/venv_sk$SK_VER}"; export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
PY="nice -n 15 $SK_VENV/bin/python -u"; XG="$HERE/xg_v4"
# les scripts du tronc (lab_base, mp_build) et j3_D_a_dur ecrivent en dur dans /home/claude/lab : interdits si LAB est factice
REAL=0; [ "$(readlink -f "$LAB")" = "/home/claude/lab" ] && REAL=1
ok()   { echo "  [ok] $*"; }
fail() { echo "  [ECHEC] $*"; exit 1; }
need() { for f in "$@"; do ls $f >/dev/null 2>&1 || fail "entree manquante : $f"; done; }
have() { [ -z "${FORCE:-}" ] || return 1; for f in "$@"; do ls $f >/dev/null 2>&1 || return 1; done; return 0; }
run()  { local n="$1" nom="$2"; shift 2; echo "== etape $n : $nom ($(date +%H:%M:%S))"; ( "$@" ) > "$LOG/$n-$nom.log" 2>&1 || { tail -25 "$LOG/$n-$nom.log"; fail "etape $n ($nom), journal $LOG/$n-$nom.log"; }; tail -4 "$LOG/$n-$nom.log" | sed 's/^/    /'; }
step() { [ "$1" -ge "$DEB" ] && [ "$1" -le "$FIN" ]; }
SEAS_RAW=$(seq 2010 2026); SEAS_XG=$(seq 2010 2026)

# 0. installation : famtest.py / strange_lib.py dans /home/claude/scripts (les scripts recuperes font « from famtest import ... »)
if step 0; then echo "== etape 0 : installation"; mkdir -p /home/claude/scripts; cp "$HERE/famtest.py" "$HERE/strange_lib.py" /home/claude/scripts/
  python3 -c "import pandas, lightgbm, pyarrow" 2>/dev/null || pip install --quiet lightgbm pyarrow || fail "paquets python"
  [ -x "$SK_VENV/bin/python" ] || { python3 -m venv --system-site-packages "$SK_VENV" && "$SK_VENV/bin/pip" install --quiet "scikit-learn==$SK_VER"; } || fail "venv scikit-learn $SK_VER"
  ok "famtest, strange_lib installes ; paquets presents"; fi
# controle de la version epinglee (toutes les etapes)
V=$("$SK_VENV/bin/python" -c "import sklearn; print(sklearn.__version__)" 2>/dev/null); [ "$V" = "$SK_VER" ] || fail "scikit-learn $V au lieu de $SK_VER dans $SK_VENV (lancer l'etape 0)"
# 1. controle des entrees (telechargees par les autres agents)
if step 1; then echo "== etape 1 : entrees"
  for y in $SEAS_RAW; do s="$y$((y+1))"; for k in skater_summary skater_realtime skater_powerplay goalie_summary team_summary team_powerplay; do [ -f "$LAB/raw/${k}_$s.json" ] || echo "  manque raw/${k}_$s.json"; done; done
  for y in $SEAS_XG; do echo -n "  nhl_raw/$y : $(ls $LAB/nhl_raw/$y 2>/dev/null | grep -c json.gz) matchs ;"; done; echo
  for f in careers.json bios.json; do [ -f "$LAB/$f" ] && ok "$f" || echo "  manque $f"; done
  [ -f "$LAB/pre_players.csv" ] || [ -d "$LAB/pre" ] || echo "  manque pre/ (matchs preparatoires)"
  ls $LAB/mp_shots/shots_2026.zip >/dev/null 2>&1 && ok "mp_shots" || echo "  manque mp_shots/ (tirs MoneyPuck : comparaison seulement)"
  [ -f "$LAB/mp_games.pkl" ] || ls $LAB/mp/*.pkl >/dev/null 2>&1 && ok "MoneyPuck match par match" || echo "  manque mp/ ou mp_games.pkl (Strange avec MoneyPuck impossible ; V4 seul)"; fi
# 2. journaux de matchs -> sk.pkl, tg.pkl, gl.pkl (tronc : lab_base.py)
if step 2 && [ $REAL = 0 ]; then echo "  etape 2 sautee (LAB factice : lab_base.py ecrit dans /home/claude/lab)"; elif step 2; then if have "$LAB/sk.pkl" "$LAB/tg.pkl" "$LAB/gl.pkl"; then ok "etape 2 deja faite (sk, tg, gl)"; else need "$LAB/raw/skater_summary_20252026.json" "$LAB/raw/skater_summary_20262027.json"
  run 2 lab_base $PY "$TRONC/lab_base.py"; fi; fi
# 3. matchs preparatoires -> pre_players.csv
if step 3; then if have "$LAB/pre_players.csv"; then ok "etape 3 deja faite"; else need "$LAB/pre"; run 3 pre_build $PY "$HERE/pre_build.py"; fi; fi
# 4-9. xG V4 (= xg_v2.2) : mains, tirs, modeles hors echantillon, recalage, tables, controle contre MoneyPuck
if step 4; then if have "$LAB/xg_v4/mains.json"; then ok "etape 4 deja faite"; else run 4 xg_mains bash -c "cd '$XG' && $PY mains.py"; fi; fi
if step 5; then need "$LAB/nhl_raw/2026"; run 5 xg_build bash -c "cd '$XG' && $PY build.py $NP $(echo $SEAS_XG)"; fi
if step 6; then need "$LAB/xg_v4/tirs_2026.parquet"; FIRST=$(ls $LAB/xg_v4/tirs_*.parquet | sed 's/.*tirs_\([0-9]*\).*/\1/' | sort -n | head -1)
  [ "$FIRST" -le 2010 ] || echo "  ATTENTION : tirs depuis $FIRST seulement (prevu 2010) ; modele v2 (train.py) a partir de $((FIRST+2))"
  T1=$(( FIRST+2 > 2012 ? FIRST+2 : 2012 )); [ $T1 -le 2020 ] && Y1="$(seq -s ' ' $T1 2020)" || Y1=""
  run 6 xg_train bash -c "cd '$XG' && { [ -z '$Y1' ] || $PY train.py $Y1; } && $PY train_v21.py $(seq -s ' ' 2021 2026)"
  for y in $(seq $T1 2026); do [ -f "$LAB/xg_v4/xg_$y.parquet" ] || fail "xg_$y.parquet"; done; ok "predictions par tir $T1-2026"; fi
if step 7; then if have "$LAB/xg_v4/xg_final.parquet" "$LAB/xg_v4/donnees_xg/joueurs.csv"; then ok "etape 7 deja faite"; else need "$LAB/xg_v4/xg_2026.parquet"; run 7 xg_export bash -c "cd '$XG' && $PY export.py"; fi; fi
if step 8; then if have "$LAB/xg_v4/player_games.pkl"; then ok "etape 8 deja faite"; else need "$LAB/xg_v4/xg_final.parquet"; run 8 xg_pg bash -c "cd '$XG' && $PY pg.py 2026"; fi; fi
if step 9; then if ls $LAB/mp_shots/shots_2026.zip >/dev/null 2>&1; then run 9 xg_eval_live bash -c "cd '$XG' && $PY eval_tirs.py live"; else echo "  etape 9 sautee : pas de tirs MoneyPuck 2026"; fi; fi
# 10. MoneyPuck match par match -> xg_mp/player_games.pkl (facultatif)
if step 10; then if have "$LAB/xg_mp/player_games.pkl"; then ok "etape 10 deja faite"
  elif [ -f "$LAB/mp_games.pkl" ]; then run 10 mp_pg $PY "$HERE/mp_pg.py"
  elif ls $LAB/mp/*.pkl >/dev/null 2>&1 && [ $REAL = 1 ]; then run 10a mp_build $PY "$TRONC/mp_build.py"; run 10 mp_pg $PY "$HERE/mp_pg.py"
  else echo "  etape 10 sautee : pas de MoneyPuck match par match (Strange avec V4 seul)"; fi; fi
# 11. base d'avant-saison v7.1 PAR STAT, honnete (2016-2026)
if step 11; then need "$LAB/sk.pkl" "$LAB/careers.json" "$LAB/pre_players.csv"; run 11 v71ps $PY "$HERE/v71ps.py"
  for y in $(seq 2016 2026); do [ -f "$LAB/honest_v71ps_parts/$y.pkl" ] || fail "honest_v71ps_parts/$y.pkl"; done; ok "11 saisons de base v7.1 par stat"; fi
# 12-13. banc d'essai : situations, reglage de la formule, tables OF9
if step 12; then need "$LAB/honest_v71ps_parts/2026.pkl"; ls $LAB/xg_v4/player_games.pkl $LAB/xg_mp/player_games.pkl >/dev/null 2>&1 || echo "  ATTENTION : une source xG manque"
  run 12 strange_core $PY "$HERE/strange_core.py"; fi
if step 13; then need "$LAB/kodo12/O_core.pkl"; run 13 x0_v7ps $PY "$HERE/x0_v7ps.py"; need "$LAB/kodo12/OF9_honnete.pkl"; fi
# 14. resultats de reference (Strange 14,452 MP / 14,442 V4 ; Xavier + xG 14,621 ; formule app 14,764)
if step 14; then run 14 strange_eval $PY "$HERE/strange_eval.py"; fi
# 15. Strange production 2026-27 (ridge final, constantes, verification, projections)
if step 15; then need "$LAB/kodo12/OF9_${XG_PROD:-v4}.pkl"; run 15 strange_prod $PY "$HERE/strange_prod.py"; need "$LAB/jan3/A_strange_prod/projections_2026-27.csv"; fi
# 16. G6 gardiens
if step 16; then need "$LAB/gl.pkl" "$LAB/tg.pkl"; run 16 g6 $PY "$HERE/g6.py"; fi
# 17-18. durabilite (idee 09 reconstruite) et volet fantasy des cartes
if step 17; then need "$LAB/sk.pkl" "$LAB/careers.json"; run 17 dur09 $PY "$HERE/dur09.py"; fi
if step 18; then need "$LAB/jan3/A_strange_prod/projections_2026-27.csv" "$LAB/kodo_idees/09_fourchettes/T_ranges.pkl"; run 18 volet_calc $PY "$HERE/volet_calc.py"; fi
# 19. verification 2026-27 de la durabilite (script recupere, inchange)
if step 19 && [ $REAL = 1 ]; then run 19 j3_D_a_dur bash -c "mkdir -p '$LAB/jan3/D_secondaires' && $PY /home/claude/scripts/j3_D_a_dur.py"; fi
echo "== chaine terminee ($(date +%H:%M:%S)) ; resultats : $LAB/chaine_resultats/ , journaux : $LOG/"
