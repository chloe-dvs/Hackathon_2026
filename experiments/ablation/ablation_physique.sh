#!/bin/zsh
# Ablation des blocs physiques horaires (src/features/physique.py) avec `python -m src.cv`.
# Référence M4 = les 4 blocs physiques à False ; use_poids_climat reste à False,
# sauf dans « poids_climat » (complet + pondération par climat). Chaque configuration est mesurée en CV par
# station, sur 3 partitions aléatoires (graines 0,1,2) et sur le pli 2025.
# Usage : zsh experiments/ablation/ablation_physique.sh <train_dir> <sortie>
set -u
TRAIN=$1; OUT=$2
typeset -A CONFIGS
CONFIGS=(
  m4               '{"use_surface": false, "use_cart": false, "use_penman": false, "use_hysteresis": false, "use_poids_climat": false}'
  complet          '{"use_poids_climat": false}'
  sans_surface     '{"use_surface": false, "use_poids_climat": false}'
  sans_cart        '{"use_cart": false, "use_poids_climat": false}'
  sans_penman      '{"use_penman": false, "use_poids_climat": false}'
  sans_hysteresis  '{"use_hysteresis": false, "use_poids_climat": false}'
  poids_climat     '{}'
  m4_penman        '{"use_surface": false, "use_cart": false, "use_hysteresis": false, "use_poids_climat": false}'
)
typeset -A MODES
MODES=(stations '' graines '--graines 0,1,2' an2025 '--annees-val 2025')
for mode in stations graines an2025; do
  mkdir -p "$OUT/$mode"
  for nom in m4 complet sans_surface sans_cart sans_penman sans_hysteresis m4_penman poids_climat; do
    f="$OUT/$mode/$nom"
    if [[ -s "$f.txt" ]]; then echo "[repris] $mode $nom"; continue; fi
    echo "[$(date +%H:%M:%S)] $mode $nom"
    python3 -m src.cv --train "$TRAIN" --params "${CONFIGS[$nom]}" ${=MODES[$mode]} > "$f.tmp" 2>&1 \
      && mv "$f.tmp" "$f.txt" || echo "  échec, voir $f.tmp"
  done
done
echo "[fin] $(date +%H:%M:%S)"
