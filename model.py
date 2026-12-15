"""Point d'entrée lu par run.py du kit : `python run.py --team <racine du dépôt> ...`.

run.py ajoute le dossier de l'équipe au sys.path puis charge ce fichier : la classe Model
vient de src/model.py. Paramètres du constructeur (booléens des contributions) : voir src/model.py.
"""

from src.model import Model  # noqa: F401
