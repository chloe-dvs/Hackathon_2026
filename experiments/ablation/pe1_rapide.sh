#!/usr/bin/env bash
# Essai rapide PE1.1 et calibration du classifieur (plan #42) sur ma machine : M6 sans modèle horaire
# (CV de M6 complet > 2 h ici), indicateur 2018 actif, outre-mer retiré. CV fixe et pli 2025.
# Sorties JSON dans experiments/ablation/pe1_rapide/<mode>/<config>.txt ; reprend si une sortie existe.
set -u
cd "$(dirname "$0")/../.."
TRAIN=${TRAIN:-data/raw/kaggle/train}
PY=${PY:-python3}
CLASSIF='{"max_leaf_nodes": 31, "l2_regularization": 10.0}'
for mode in stations an2025; do
  case $mode in stations) opt="" ;; an2025) opt="--annees-val 2025" ;; esac
  mkdir -p experiments/ablation/pe1_rapide/$mode
  for config in m6_v2 pe1_1 pe1_1_classif_regularise; do
    out=experiments/ablation/pe1_rapide/$mode/$config.txt
    [ -s "$out" ] && continue
    echo "[$(date +%H:%M:%S)] $mode $config"
    case $config in
      m6_v2) $PY -m src.cv --train "$TRAIN" --sans-outremer --params '{"use_horaire": false, "use_deux_etages": false}' $opt > "$out.tmp" ;;
      pe1_1) $PY -m src.cv --train "$TRAIN" --sans-outremer --params '{"use_horaire": false}' $opt > "$out.tmp" ;;
      pe1_1_classif_regularise) $PY experiments/ablation/deux_temps.py --classifieur "$CLASSIF" --train "$TRAIN" --sans-outremer --params '{"use_horaire": false}' $opt > "$out.tmp" ;;
    esac && mv "$out.tmp" "$out"
  done
done
echo "[fin] $(date +%H:%M:%S)"
