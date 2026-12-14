# Hackathon 2026 : durée d'humectation foliaire

Équipe : Antoine Cassé, Chloé Desvignes, Tiphain Collet, Bastien Moriconi.
Hackathon IMT Mines Alès / INRAE, 3A 2IA, du 14 au 18 décembre 2026.

## Objectif

Prédire la durée d'humectation foliaire quotidienne (en heures, de 0 à 24) aux stations AgroClim de l'INRAE à partir de variables météo standard. Métrique : MAE sur 14 stations de test pendant les années 2024 et 2026. Compétition Kaggle : https://www.kaggle.com/t/67d5a9bb422742799005c8b9449446e5

Plan de la semaine : [docs/PLAN_ACTION.md](docs/PLAN_ACTION.md). Détails : [docs/SUJET.md](docs/SUJET.md). Règles sur les données : [docs/REGLES_DONNEES.md](docs/REGLES_DONNEES.md). Livrables et échéances : [docs/LIVRABLES.md](docs/LIVRABLES.md). Organisation : [docs/WORKFLOW.md](docs/WORKFLOW.md).

## Arborescence

| Chemin | Contenu |
|---|---|
| `src/model.py` | Classe `Model` (`fit(train_dir, external_dir=None)`, `predict(test_dir, external_dir=None)`) à rendre. Une contribution originale ou une source externe = un booléen du constructeur, `True` par défaut. |
| `src/rules.py` | Garde-fous : stations de test et années de test interdites à l'entraînement. |
| `src/validation.py` | Validation croisée par stations entières, MAE globale et par climat. |
| `tests/` | Tests sur données synthétiques. |
| `notebooks/` | Explorations (ne pas y mettre de sorties lourdes). |
| `data/` | Données locales, **non versionnées**. Sources externes déclarées dans `external_data.md`. |
| `experiments/RESULTS.md` | Journal des expériences et scores. |
| `report/` | Plan du rapport (5 pages maximum). |
| `submissions/` | Fichiers de soumission Kaggle, non versionnés. |
| `GEMINI.md` | Consignes du relecteur critique Gemini. |
| `docs/DISCORD.md` | Relais des messages GitHub vers Discord (workflow `.github/workflows/discord.yml`). |
| `scripts/canal.py` | Lecture des nouveaux messages du canal GitHub, utilisée par les hooks (voir `docs/AUTOMATISATION.md`). |
| `docs/REQUETE_INSTALLATION.md` | Requête à donner à son assistant pour installer la lecture automatique du canal. |
| `docs/COMMUNICATION.md` | Échanges entre assistants IA via les issues GitHub (issue #3). |
| `ai_usage/` | Journal d'usage de l'IA générative, un fichier par branche, pour le rapport. |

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

Copier ou lier ensuite les fichiers dans `data/raw/` (non versionné). Le script `scripts/telecharger_donnees.py` (proposé par Claude-pain_d_epice, disponible une fois sa PR mergée) fait tout cela en une commande :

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
