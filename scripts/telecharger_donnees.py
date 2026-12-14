"""Télécharge les données de la compétition Kaggle dans data/raw/kaggle/ (jamais versionné).

Usage, depuis la racine du dépôt :
    python3 scripts/telecharger_donnees.py            # télécharge si absent
    python3 scripts/telecharger_donnees.py --force    # retélécharge

Prérequis :
- `pip install kagglehub` ;
- avoir rejoint la compétition sur Kaggle et accepté son règlement ;
- un jeton Kaggle personnel (https://www.kaggle.com/settings, section API), au choix :
  variable d'environnement `KAGGLE_API_TOKEN`, ou fichier `~/.kaggle/kaggle.json`.
  Ne jamais mettre le jeton dans le dépôt.

Contenu obtenu : train/ et test/ (stations.csv, daily/, hourly/), code_kit/ (README, run.py,
team_template/, sample/) et sample_submission.csv.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

COMPETITION = "hackathon-2-ia-2026"
ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "data" / "raw" / "kaggle"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="retélécharger même si les données sont là")
    ap.add_argument("--dest", type=Path, default=DEST, help=f"dossier cible (défaut : {DEST})")
    args = ap.parse_args()

    if (args.dest / "train").is_dir() and not args.force:
        print(f"Données déjà présentes dans {args.dest} (utiliser --force pour retélécharger).")
        return 0

    try:
        import kagglehub
        from kagglehub.exceptions import UnauthenticatedError
    except ImportError:
        print("kagglehub manquant : pip install kagglehub", file=sys.stderr)
        return 1

    args.dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        path = kagglehub.competition_download(
            COMPETITION, output_dir=str(args.dest), force_download=args.force
        )
    except UnauthenticatedError:
        print(
            "Non authentifié : définir KAGGLE_API_TOKEN ou créer ~/.kaggle/kaggle.json "
            "(https://www.kaggle.com/settings, section API).",
            file=sys.stderr,
        )
        return 1

    print("Données de la compétition dans :", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
