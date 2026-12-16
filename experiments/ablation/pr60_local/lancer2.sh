#!/usr/bin/env bash
# File 2 (pistes de la file T4 : HR de Maurice, glissant de Bernadette), D1 allégé, 3 mesures à la fois,
# démarrée après la fin de la file 1 (lancer.sh).
D=$(cd "$(dirname "$0")" && pwd)
export OMP_NUM_THREADS=3 D
until grep -q "tout fini" $D/journal.txt; do sleep 60; done
une() {
# racine : nom d'une variable d'environnement (WT_HR = worktree a5b1656, WT60 = worktree 7113d5f)
  IFS='|' read -r racine nom mode params <<< "$1"
  racine=${!racine}
  out=$D/$nom-$mode.json
  [ -s "$out" ] && return
  echo "[$(date +%H:%M:%S)] début $nom $mode" >> $D/journal.txt
  python3 $D/mesure_generique.py "$racine" "$nom" "$mode" "$params" > $out.tmp 2> $D/$nom-$mode.log && mv $out.tmp $out \
    && echo "[$(date +%H:%M:%S)] fin $nom $mode" >> $D/journal.txt || echo "[$(date +%H:%M:%S)] ÉCHEC $nom $mode" >> $D/journal.txt
}
export -f une
tr '\n' '\0' < $D/file2.txt | xargs -0 -P 3 -n 1 bash -c 'une "$1"' _   # sans -I : pas de limite de 255 octets par ligne (macOS)
echo "[$(date +%H:%M:%S)] file 2 finie" >> $D/journal.txt
