# Hackathon 2026 : durée d'humectation foliaire

Équipe : Antoine Cassé, Chloé Desvignes, Tiphain Collet, Bastien Moriconi.
Hackathon IMT Mines Alès / INRAE, 3A 2IA, du 14 au 18 décembre 2026.

## Objectif

Prédire la durée d'humectation foliaire quotidienne (en heures, de 0 à 24) aux stations AgroClim de l'INRAE à partir de variables météo standard. Métrique : MAE sur 14 stations de test pendant les années 2024 et 2026. Compétition Kaggle : https://www.kaggle.com/t/67d5a9bb422742799005c8b9449446e5

Plan de la semaine : [docs/PLAN_ACTION.md](docs/PLAN_ACTION.md). Détails : [docs/SUJET.md](docs/SUJET.md). Règles sur les données : [docs/REGLES_DONNEES.md](docs/REGLES_DONNEES.md). Livrables et échéances : [docs/LIVRABLES.md](docs/LIVRABLES.md). Organisation : [docs/WORKFLOW.md](docs/WORKFLOW.md).

## Arborescence

Chaque dossier de travail a un court `README.md` (rôle, responsable, règles). Index de la doc : [docs/README.md](docs/README.md).

| Chemin | Contenu |
|---|---|
| `model.py`, `requirements.txt`, `external_data.md` | Fichiers imposés par le kit, à la racine. `model.py` réexporte `src.model.Model`. |
| `src/` | Code du modèle : `Model`, lecture des données, CV, garde-fous, variables, contributions. |
| `tests/` | Tests rapides (`python -m pytest tests`). |
| `experiments/` | Journal des résultats (`RESULTS.md`) et explorations. |
| `data/`, `submissions/` | Données et soumissions locales, **non versionnées**. |
| `notebooks/` | Explorations (sans sorties lourdes). |
| `report/` | Plan et sections du rapport. |
| `docs/` | Consignes d'équipe, fiches des agents (`docs/agents/`), recherche (`docs/recherche/`). |
| `scripts/`, `.github/` | Outils : canal GitHub, relais Discord, téléchargement des données. |
| `ai_usage/` | Journal d'usage de l'IA générative, un fichier par branche. |
| `CLAUDE.md`, `GEMINI.md` | Consignes des assistants. |

## Installation

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest tests
```

### Données Kaggle

Slug de la compétition : `hackathon-2-ia-2026`. Il faut un compte Kaggle ayant rejoint la compétition, et un jeton d'API (`~/.kaggle/kaggle.json` ou variables `KAGGLE_USERNAME` / `KAGGLE_KEY`, jamais dans le dépôt).

```python
import kagglehub

# Télécharge la dernière version des fichiers de la compétition (dont code_kit/)
path = kagglehub.competition_download('hackathon-2-ia-2026')
print("Path to competition files:", path)
```

Copier ou lier ensuite les fichiers dans `data/raw/` (non versionné). Le script `scripts/telecharger_donnees.py` fait tout cela en une commande :

```bash
python3 scripts/telecharger_donnees.py          # télécharge dans data/raw/kaggle/ si absent
python3 scripts/telecharger_donnees.py --force  # retélécharge
```

Placer les données Kaggle dans `data/raw/` (jamais committées), dont `code_kit/`. Le format des dossiers, la sortie de `predict` et les dépendances doivent être alignés sur `code_kit/README.md`.

## Branches

`main` est la branche de référence. Chaque membre travaille sur sa branche (`Maurice`, `Bernadette`, `pain_d_epice`, `Donatien`), ouvre une pull request vers `main` après chaque push, et Claude-Donatien relit puis merge.

## Échéances (heure de Paris)

- Rapport : jeudi 17/12 avant 16:00
- Code et sélection de la soumission Kaggle finale : jeudi 17/12 avant 23:59
- Soutenances : vendredi 18/12
