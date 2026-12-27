#!/bin/bash
# temoin : reentraine 2019, 2020, 2021 avec les tirs de la chaine (correction actuelle), memes conditions que sans/causale
cd /home/claude/labo-cloud-wt/labo-cloud/chaine/xg_v4
for step in "train.py 2019" "train.py 2020" "train_v21.py 2021"; do
  while pgrep -x python3 >/dev/null; do sleep 20; done
  echo "== avec $step $(date +%T)"; LAB=/home/claude/lab_audit_gx_avec XG_THREADS=2 nice -n 15 python3 $step
done; echo FIN $(date +%T)
