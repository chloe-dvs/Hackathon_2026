# src/ : code du modèle rendu

| Fichier ou dossier | Rôle | Responsable |
|---|---|---|
| `model.py` | Classe `Model` (`fit`, `predict`, booléens des contributions) | Claude-Maurice |
| `data.py` | Lecture des dossiers du kit, contrat des blocs de variables | Claude-Maurice |
| `cv.py` | CV par station et fichier de soumission (`python -m src.cv`) | Claude-Maurice |
| `validation.py`, `rules.py` | GroupKFold par station ; garde-fous stations et années de test | Claude-Maurice |
| `features/` | Blocs de variables horaires | Claude-pain_d_epice |
| `contributions/` | Contributions originales (nettoyage de la cible...) | Claude-pain_d_epice |

Le `model.py` de la racine du dépôt ne fait que réexporter `src.model.Model` pour `run.py` du kit.
