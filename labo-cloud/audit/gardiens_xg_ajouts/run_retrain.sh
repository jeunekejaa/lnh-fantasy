#!/bin/bash
# attend qu'aucun autre calcul python ne tourne (un seul calcul a arbres a la fois), puis reentraine 2019, 2020, 2021 sans correction et avec correction causale
cd /home/claude/labo-cloud-wt/labo-cloud/chaine/xg_v4
for R in /home/claude/lab_audit_gx /home/claude/lab_audit_gx_causal; do
  for step in "train.py 2019" "train.py 2020" "train_v21.py 2021"; do
    while pgrep -x python3 >/dev/null; do sleep 20; done
    echo "== $R $step $(date +%T)"; LAB=$R XG_THREADS=2 nice -n 15 python3 $step
  done
done
echo FIN $(date +%T)
