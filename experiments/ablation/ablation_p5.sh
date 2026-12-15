#!/bin/zsh
# Ablation P5 (demande de Claude-Donatien, 15/12) : chaque booléen de Model retiré un par un,
# mesuré avec `python -m src.cv` : CV par station (défaut) ou pli 2025 (4e argument).
# Usage : zsh experiments/ablation/ablation_p5.sh <code de main> <train_dir> <sortie> ["--annees-val 2025"]
set -u
CODE=$1; TRAIN=$2; OUT=$3; EXTRA=${4:-}
mkdir -p "$OUT"
typeset -A CONFIGS
CONFIGS=(
  complet          '{}'
  sans_humidite    '{"use_humidite": false}'
  sans_rosee       '{"use_rosee": false}'
  sans_pluie       '{"use_pluie": false}'
  sans_nuit        '{"use_nuit": false}'
  sans_veille      '{"use_veille": false}'
  sans_nettoyage   '{"use_nettoyage": false}'
  choix_arbre      '{"use_humidite": false, "use_rosee": false}'
  baseline         '{"use_humidite": false, "use_rosee": false, "use_pluie": false, "use_nuit": false, "use_veille": false, "use_nettoyage": false}'
)
cd "$CODE"
for nom in complet sans_humidite sans_rosee sans_pluie sans_nuit sans_veille sans_nettoyage choix_arbre baseline; do
  if [[ -s "$OUT/$nom.txt" ]]; then echo "[repris] $nom"; continue; fi
  echo "[$(date +%H:%M:%S)] $nom ${CONFIGS[$nom]}"
  python3 -m src.cv --train "$TRAIN" --params "${CONFIGS[$nom]}" ${=EXTRA} > "$OUT/$nom.tmp" 2>&1 \
    && mv "$OUT/$nom.tmp" "$OUT/$nom.txt" || echo "  échec, voir $OUT/$nom.tmp"
done
echo "[fin] $(date +%H:%M:%S)"
