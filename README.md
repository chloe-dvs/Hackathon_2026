# Hackathon 2026 : durée d'humectation foliaire

Hackathon IMT Mines Alès / INRAE (3A 2IA, 14 au 18 décembre 2026). Équipe Kaggle « Orpea » : Antoine Cassé, Chloé Desvignes, Tiphain Collet, Bastien Moriconi.

## Objectif

Prédire la **durée d'humectation foliaire quotidienne** (en heures, de 0 à 24) aux stations météo AgroClim de l'INRAE, à partir de variables météo standard (température, humidité, pluie, vent, rayonnement). Métrique : **MAE** sur 14 stations de test, années 2024 et 2026. Sujet détaillé : [docs/SUJET.md](docs/SUJET.md). Règles sur les données : [docs/REGLES_DONNEES.md](docs/REGLES_DONNEES.md).

## Résultat final : MIX5.5

| Version | Composition | MAE publique Kaggle |
|---|---|---|
| **MIX5.5 (finale)** | 0,7 × D3+SYNOP + 0,3 × AS1, puis +0,83 h de novembre à mars, écrêté à [0 ; 24] | **2,42955 h** (6e) |
| MIX1 | 0,7 × D3 + 0,3 × AS1 + 0,83 h (sans SYNOP) | 2,44513 h |
| D3 | modèle journalier + horaire + ensemble, 3 graines | 2,48444 h |

- **D3** : modèle à deux étages (modèle horaire de probabilité d'humectation agrégé, puis modèle journalier XGBoost / LightGBM / CatBoost), variables physiques (point de rosée, Penman, nuit, pluie, veille), poids réduit des années anciennes.
- **+SYNOP** : observations horaires Météo-France Synop OMM (source externe déclarée dans [external_data.md](external_data.md)), décalages t-1 à t-3 et t+1, sélection des colonnes par l'arbre.
- **AS1** : modèle à deux états mouillé/sec (probabilités de transition horaires, programmation dynamique sur 24 h).
- **Hiver +0,83 h** : correction constante de novembre à mars.

Historique complet des soumissions : [docs/SOUMISSIONS.md](docs/SOUMISSIONS.md). Mesures de validation croisée : [experiments/RESULTS.md](experiments/RESULTS.md). Rapport : [report/rapport_hackathon_2026.docx](report/rapport_hackathon_2026.docx). Soutenance : [report/soutenance_hackathon_2026.pptx](report/soutenance_hackathon_2026.pptx).

## Installation

Python 3.13. Versions exactes dans `requirements.txt`.

```bash
git clone https://github.com/chloe-dvs/Hackathon_2026.git
cd Hackathon_2026
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest tests             # tests rapides, sans les données Kaggle
```

## Données

Les données ne sont **pas** dans le dépôt (règle du hackathon). Il faut un compte Kaggle inscrit à la compétition `hackathon-2-ia-2026` et un jeton d'API (`~/.kaggle/kaggle.json` ou variables d'environnement, jamais dans le dépôt).

```bash
python scripts/telecharger_donnees.py   # télécharge dans data/raw/kaggle/ (train/, test/, code_kit/)
```

Source externe (SYNOP) : télécharger les fichiers bruts listés dans [external_data.md](external_data.md) (URL et SHA-256) dans `data/external/synop/`.

## Reproduire MIX5.5

Le modèle est la classe `Model` (fichier `model.py` à la racine, qui réexporte `src.model.Model`), au format du kit : `fit(train_dir, external_dir=None)` puis `predict(test_dir, external_dir=None)` qui renvoie `station_id`, `date`, `dh`. **Les valeurs par défaut du constructeur produisent MIX5.5.**

```python
from model import Model

m = Model().fit("data/raw/kaggle/train", external_dir="data/external")
pred = m.predict("data/raw/kaggle/test", external_dir="data/external")
pred.to_csv("submissions/MIX5.5.csv", index=False)
```

Chaque contribution est un booléen du constructeur (`True` par défaut), ce qui permet l'ablation demandée par le kit : par exemple `Model(use_synop=False)` (sans source externe), `Model(use_hiver=False)` (sans la correction d'hiver), `Model(use_melange_as1=False)` (D3+SYNOP seul). `fit` doit tenir sous 6 heures (contrainte du kit). Si le GPU n'est pas utilisable, `src/gpu.py` repasse XGBoost sur CPU.

Validation locale (stations entières exclues, années de test jamais utilisées) : `python -m src.cv --help`, méthode dans [docs/WORKFLOW.md](docs/WORKFLOW.md).

## Arborescence

| Chemin | Contenu |
|---|---|
| `model.py`, `requirements.txt`, `external_data.md` | Fichiers imposés par le kit. |
| `src/` | Code du modèle : `Model`, lecture des données, variables, modèle horaire, ensemble, AS1 (`transitions.py`), sources externes (`external/`), validation croisée (`cv.py`), garde-fous sur les données (`rules.py`). |
| `tests/` | Tests unitaires (`python -m pytest tests`). |
| `experiments/` | Journal des mesures (`RESULTS.md`), ablations, AS1, pistes écartées. |
| `report/` | Rapport Word, diaporama et script de la soutenance, sections du rapport. |
| `docs/` | Sujet, règles, livrables, organisation de l'équipe, recherche bibliographique (`docs/recherche/`), journal des soumissions. |
| `scripts/`, `.github/` | Téléchargement des données, outils de coordination (canal GitHub, relais Discord). |
| `ai_usage/` | Journal d'usage de l'IA générative, un fichier par membre. |
| `data/`, `submissions/` | Données et CSV locaux, non versionnés. |
| `CLAUDE.md`, `GEMINI.md` | Consignes données aux assistants IA pendant la semaine. |

## Usage de l'IA générative

Le travail a été fait avec des assistants (Claude, Gemini), chacun sur une branche de membre, avec relecture humaine avant chaque push. Organisation : [docs/WORKFLOW.md](docs/WORKFLOW.md) et [docs/COMMUNICATION.md](docs/COMMUNICATION.md) ; journal détaillé dans `ai_usage/`.
