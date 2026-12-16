#!/usr/bin/env bash
# Lance 3 files en parallèle (ref, penman, synop), chacune : fixe puis 2025 puis 2023. Reprend si une sortie existe.
D=/Users/tiphaincollet/Desktop/Hackathon_2026/experiments/ablation/pr60_local
WT=${WT:-/private/tmp/claude-501/s/525152526787/scratchpad/wt60}
export OMP_NUM_THREADS=3
for config in ref penman synop; do
  ( for mode in fixe 2025 2023; do
      out=$D/$config-$mode.json
      [ -s "$out" ] && continue
      echo "[$(date +%H:%M:%S)] début $config $mode" >> $D/journal.txt
      python3 $D/mesure.py $WT $config $mode > $out.tmp 2> $D/$config-$mode.log && mv $out.tmp $out \
        && echo "[$(date +%H:%M:%S)] fin $config $mode" >> $D/journal.txt \
        || echo "[$(date +%H:%M:%S)] ÉCHEC $config $mode" >> $D/journal.txt
    done ) &
done
wait
echo "[$(date +%H:%M:%S)] tout fini" >> $D/journal.txt
