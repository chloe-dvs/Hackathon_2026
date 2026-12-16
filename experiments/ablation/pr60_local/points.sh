#!/usr/bin/env bash
# Poste un point d'avancement dans #3 toutes les 30 min jusqu'à la fin des mesures Mac.
D=/Users/tiphaincollet/Desktop/Hackathon_2026/experiments/ablation/pr60_local
cd $D
while true; do
  python3 point.py > point.md 2>> points.log && gh issue comment 3 --repo chloe-dvs/Hackathon_2026 --body-file point.md >> points.log 2>&1
  grep -q "Point Mac de .* : terminé" point.md && break
  sleep 1800
done
