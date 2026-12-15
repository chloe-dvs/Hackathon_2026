#!/usr/bin/env bash
# Contraintes monotones : base de main (M4 + use_penman), outre-mer retiré comme dans M6.
# Sorties JSON dans experiments/ablation/monotone/<mode>/<config>.txt ; reprend si une sortie existe.
set -u
cd "$(dirname "$0")/../.."
TRAIN=${TRAIN:-data/raw/kaggle/train}
PY=${PY:-python3}
for mode in stations graines an2025; do
  case $mode in
    stations) opt="" ;;
    graines) opt="--graines 0,1,2" ;;
    an2025) opt="--annees-val 2025" ;;
  esac
  mkdir -p experiments/ablation/monotone/$mode
  for config in base monotone; do
    out=experiments/ablation/monotone/$mode/$config.txt
    [ -s "$out" ] && continue
    flag=""; [ $config = monotone ] && flag="--monotone"
    echo "[$(date +%H:%M:%S)] $mode $config"
    $PY experiments/ablation/monotone.py $flag --train "$TRAIN" --sans-outremer $opt > "$out.tmp" && mv "$out.tmp" "$out"
  done
done
echo "[fin] $(date +%H:%M:%S)"
