#!/usr/bin/env bash
# Essais rapides des pistes M7 de pain_d_epice sur ma machine (plan #36) : M6 sans le modèle horaire
# (variante V2, réglage 1, outre-mer retiré), la CV de M6 complet étant trop longue ici (> 2 h par CV).
# Configs : base, monotone (contraintes monotones), deux_temps_mediane, deux_temps_porte.
# Sorties JSON dans experiments/ablation/m7_rapide/<mode>/<config>.txt ; reprend si une sortie existe.
set -u
cd "$(dirname "$0")/../.."
TRAIN=${TRAIN:-data/raw/kaggle/train}
PY=${PY:-python3}
# use_deux_etages et use_regime_capteur coupés dans la base (M6 tel que soumis, sans horaire).
BASE='"use_horaire": false, "use_regime_capteur": false'
for mode in stations an2025 graines; do
  case $mode in
    stations) opt="" ;;
    graines) opt="--graines 0,1,2" ;;
    an2025) opt="--annees-val 2025" ;;
  esac
  mkdir -p experiments/ablation/m7_rapide/$mode
  for config in base monotone deux_temps_mediane deux_temps_porte; do
    out=experiments/ablation/m7_rapide/$mode/$config.txt
    [ -s "$out" ] && continue
    case $config in
      base) cmd="-m src.cv"; params="{$BASE, \"use_deux_etages\": false}" ;;
      monotone) cmd="experiments/ablation/monotone.py --monotone"; params="{$BASE, \"use_deux_etages\": false}" ;;
      deux_temps_mediane) cmd="-m src.cv"; params="{$BASE, \"use_deux_etages\": true}" ;;
      deux_temps_porte) cmd="experiments/ablation/deux_temps.py --deux-temps porte"; params="{$BASE, \"use_deux_etages\": false}" ;;
    esac
    echo "[$(date +%H:%M:%S)] $mode $config"
    $PY $cmd --train "$TRAIN" --sans-outremer --params "$params" $opt > "$out.tmp" && mv "$out.tmp" "$out"
  done
done
echo "[fin] $(date +%H:%M:%S)"
