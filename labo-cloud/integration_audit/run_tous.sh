#!/usr/bin/env bash
# Tous les tests de l'intégration (branche audit-3jan de lnh-fantasy). Données du labo dans /home/claude/lab ; tables de test du match 540 dans /tmp/t540 ;
# AVANT = src de main (b9a2569) extrait dans /tmp/src_b9a2569/src (git archive b9a2569 src | tar -x -C /tmp/src_b9a2569).
set -u; cd "$(dirname "$0")"; P=../portage; R=0
run() { local n="$1"; shift; local out; out=$("$@" 2>&1); local c=$?; local last; last=$(echo "$out" | tail -1); [ $c -eq 0 ] && echo "OK     $n : $last" || { echo "ÉCHEC  $n (code $c) : $last"; R=1; }; }
for f in XgV4 XgV4Model XgV4Tables Strange StrangeParams StrangeTables; do cmp -s /home/claude/lnh-fantasy/src/$f.gs $P/code/$f.gs || { echo "ÉCHEC  src/$f.gs ≠ portage"; R=1; }; done
for f in D11Model D11Tables; do cmp -s /home/claude/lnh-fantasy/src/$f.gs $P/capture/code/$f.gs || { echo "ÉCHEC  src/$f.gs ≠ portage"; R=1; }; done
run "xG V4 (portage, = src)"          node $P/test/test_xg.js
run "lignes joueur×match xG"          node $P/test/test_pg.js
run "Strange (portage, = src)"        node $P/test/test_strange.js
[ -f /tmp/html/py.json ] && run "présences HTML" node $P/test/test_html.js /tmp/html 2026020600 /tmp/html/py.json
run "arbres d-1.1 JS = Python"        node $P/capture/test/test_d11.js 2026-12-28
run "cartes : rendu = fiche Hutson"   node $P/cartes/test_cartes.js ../cartes/cartes_2026-27.json ../cartes/fiche_lane_hutson.html
run "cartes intégrées + import auto"  node tests/test_cartes_integ.js
run "capture intégrée + 2e essai"     node tests/test_capture_integ.js 2026-12-28
run "J3 intégré (sans G6)"            node tests/test_j3_integ.js
run "j3Tick intégré"                  node tests/test_tick_integ.js
run "ajouts-1.5 (règle = Python)"     node tests/test_ajouts.js
run "LINEQ retiré + ombre"            node tests/test_lineq.js
run "GSAx ombre (= b3_formule)"       node tests/test_gsax.js
run "installations automatiques"      node tests/test_auto.js
run "harnais getAppData main→final (MODEL_OFFICIEL = xavier)"   env OUT=resultat_final.txt OMBRE=ds,ds0,j3,mlq,gsx PROPS='{"J3_ON":"1","MODEL_OFFICIEL":"xavier"}' PREP='j3Backfill()' sh -c 'node harnais/run.js > /tmp/harnais_final.log; n=$(grep -c "getAppData avant/après : IDENTIQUES" harnais/resultat_final.txt); d=$(grep -c "DIFFÉRENTES" harnais/resultat_final.txt); echo "$n scénarios identiques, $d différent (témoin négatif G attendu)"; [ "$n" = 7 ] && [ "$d" = 1 ]'
[ -d /tmp/src_06398fd/src ] || { mkdir -p /tmp/src_06398fd && git -C /home/claude/lnh-fantasy archive 06398fd src | tar -x -C /tmp/src_06398fd; }
run "bascule : Strange / repli / interrupteur" node tests/test_bascule.js
run "harnais 06398fd→bascule, xavier"  env AVANT=/tmp/src_06398fd/src OUT=resultat_bascule_xavier.txt OMBRE=ds,ds0,j3 PROPS='{"J3_ON":"1","MODEL_OFFICIEL":"xavier"}' PREP='j3Backfill()' sh -c 'node harnais/run.js > /tmp/harnais_bx.log; n=$(grep -c "getAppData avant/après : IDENTIQUES" harnais/resultat_bascule_xavier.txt); d=$(grep -c "DIFFÉRENTES" harnais/resultat_bascule_xavier.txt); echo "$n scénarios identiques à 06398fd, $d différent (témoin G)"; [ "$n" = 7 ] && [ "$d" = 1 ]'
run "harnais 06398fd→bascule, strange" env AVANT=/tmp/src_06398fd/src OUT=resultat_bascule_strange.txt DUMP=/tmp/bs OMBRE=ds,ds0,j3,mx,fb,mo PROPS='{"J3_ON":"1"}' PREP='j3Backfill()' sh -c 'node harnais/run.js > /tmp/harnais_bs.log && node tests/check_bascule_harnais.js > /tmp/check_bs.log; c=$?; grep "^A " /tmp/check_bs.log; exit $c'
exit $R
