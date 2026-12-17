"""Classe Model demandée par le sujet (section 5) et les règles Kaggle.

Interface imposée par le kit (docs/LIVRABLES.md) :
- Model(**params) : chaque contribution originale et chaque source externe est un booléen,
  True par défaut ;
- fit(train_dir, external_dir=None) : tout le prétraitement et l'entraînement, retourne self ;
- predict(test_dir, external_dir=None) : DataFrame station_id, date, dh, une ligne par station
  et par jour de test_dir/daily, dh en heures (0 à 24).
Les organisateurs relancent le code avec run.py du kit, sur les données complètes, une fois
tel quel puis une fois par contribution désactivée. Le fichier rendu sera model.py à la racine
du dossier de l'équipe (à partir de team_template/model.py du kit).

Lecture des dossiers : src/data.py (load_train, load_test, read_dir).

Règles :
- 3 contributions originales au maximum ;
- fit tourne en 6 heures maximum sur les conteneurs de calcul ;
- fit n'utilise aucune ligne de station de test ni d'année de test.
"""

from __future__ import annotations

import inspect
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from .data import TARGET, RawData, add_blocks, load_test, load_train, read_dir  # noqa: F401 (réexportés)
from . import horaire, horaire_v2, transitions
from .ensemble import Ensemble
from .contributions import nettoyage
from .contributions.deux_temps import CLASSIFIEUR_REGULARISE, DeuxTemps
from .features import (
    BLOCS,
    BLOCS_PHYSIQUES,
    bloc_glissant,
    bloc_glissant_moyennes,
    bloc_regime,
    bloc_rupture_continue,
)
from .rules import assert_training_allowed
from .external.synop import variables_synop
from .features.decalages import ajouter_decalages
from .selection import choisir_colonnes

MAX_HOURS = 24.0
OUTREMER_MAX_LONGITUDE = -30.0  # Guyane et Guadeloupe : longitude < -30
NON_FEATURES = ["station_id", "h", "heure", TARGET]
TRAINING_BUDGET_SECONDS = 6 * 3600

# Mode du nettoyage de la cible (src/contributions/nettoyage.py) : "ponderer" (poids réduits,
# constantes écrites à la main, rien n'est appris). Le mode "corriger" (pseudo-étiquetage appris
# dans le pli) n'est pas branché.
NETTOYAGE_MODE = "ponderer"


def _nettoyage_cible(daily: pd.DataFrame, hourly: pd.DataFrame):
    """Poids des jours d'entraînement : capteurs bloqués ou aberrants pondérés à la baisse."""
    suspects = nettoyage.jours_suspects(daily, hourly)
    return nettoyage.poids(suspects, NETTOYAGE_MODE).reindex(daily.index), None


class Model:
    """Gradient boosting sur variables journalières, horaires et physiques (perte absolue).

    Chaque bloc de variables et chaque contribution est un booléen du constructeur, True par
    défaut, désactivable pour l'étude d'ablation (run.py --params '{"use_x": false}'). Avec
    use_deux_etages, le régresseur est le modèle à deux étages de src/contributions/deux_temps.py ;
    avec use_horaire, la somme des prédictions horaires de src/horaire.py devient une variable.
    """

    def __init__(
        self,
        use_humidite: bool = True,
        use_rosee: bool = True,
        use_pluie: bool = True,
        use_nuit: bool = True,
        use_veille: bool = True,
        use_nettoyage: bool = True,
        use_horaire: bool = True,
        use_penman: bool = True,
        use_regime_capteur: bool = True,
        use_rupture_continue: bool = False,  # D3 et MIX5.5 : False (M6.1, égalité)
        use_glissant: bool = False,  # D3 et MIX5.5 : False
        glissant_moyennes: bool = False,
        use_deux_etages: bool = True,
        pe1_classifieur_regularise: bool = False,
        use_horaire_v2: bool = True,
        use_ensemble: bool = True,
        use_reseau_horaire: bool = True,
        poids_anciens: float = 0.5,
        annee_poids_plein: int = 2019,
        horaire_n_estimators: int | None = None,
        horaire_learning_rate: float | None = None,
        horaire_passe2: bool = True,
        n_plis_horaire: int = 4,
        n_plis_reseau: int = 4,
        hr_plafond: float | None = None,
        n_graines: int = 3,  # D3 et MIX5.5 : 3 graines
        reseau_canaux_d1: bool = True,  # D3 et MIX5.5
        use_transitions: bool = False,
        use_melange_as1: bool = True,
        poids_as1: float = 0.3,
        use_hiver: bool = True,
        decalage_hiver: float = 0.83,
        poids_transitions: float = 0.5,
        n_plis_transitions: int = 4,
        hp_transitions: dict | None = None,
        poids_anciens_transitions: float | None = None,
        annee_poids_plein_transitions: int | None = None,
        date_col: str = "date",
        station_name_col: str = "station_name",
        random_state: int = 0,
        learning_rate: float = 0.05,
        max_iter: int = 400,
        max_leaf_nodes: int = 127,
        min_samples_leaf: int = 200,
        l2_regularization: float = 1.0,
        max_features: float = 0.7,
        early_stopping: bool | str = False,
        use_decalages: bool = True,
        decalages: tuple = (1, 2, 3, -1),
        use_selection: bool = True,
        selection_part_gain: float = 0.995,
        selection_max: int = 400,
        use_synop: bool = True,
        synop_complet: bool = True,
    ):
        # Blocs de variables horaires et nettoyage de la cible (Claude-pain_d_epice) : un booléen
        # chacun, True par défaut, pour l'étude d'ablation (run.py --params '{"use_x": false}').
        self.use_humidite = use_humidite
        self.use_rosee = use_rosee
        self.use_pluie = use_pluie
        self.use_nuit = use_nuit
        self.use_veille = use_veille
        self.use_nettoyage = use_nettoyage
        # Famille horaire (Claude-Maurice, décision de Donatien le 15/12) : h prédite heure par heure,
        # sommée sur le jour (plus le nombre d'heures prédites > 0,5 et le maximum horaire, suggestion
        # de Gemini-Bernadette contre le recul du type T8), variables du modèle journalier (src/horaire.py).
        self.use_horaire = use_horaire
        # Réservoir foliaire Penman-Monteith (src/features/physique.py, formules de Gemini-Bernadette) :
        # pluie et rosée le remplissent, l'évaporation le vide, heure par heure. Aucun paramètre appris.
        self.use_penman = use_penman
        # Indicateur de régime des capteurs (année >= 2018, src/features/regime.py, diagnostic de
        # Gemini-Bernadette, PR #40) : dans le modèle journalier et dans le modèle horaire.
        self.use_regime_capteur = use_regime_capteur
        # Courbe continue globale de bascule du réseau INRAE sur 2017-2019 (src/features/regime.py,
        # Gemini-Bernadette, M6.1) : vaut 1,0 dès 2020 et en 2024/2026, aucune date par station.
        self.use_rupture_continue = use_rupture_continue
        # Variables glissantes causales 7 j / 30 j par station (src/features/glissant.py,
        # Gemini-Bernadette, piste n°7) : auto-calibration hygromètre p99, anomalie radiative,
        # mémoire hydrique locale. Calcul déterministe sur les seules entrées passées.
        # glissant_moyennes=True (variante D3) : pluie moyennée par jour disponible dans la fenêtre.
        self.use_glissant = use_glissant
        self.glissant_moyennes = glissant_moyennes
        # Modèle à deux étages (src/contributions/deux_temps.py, Claude-pain_d_epice, piste M7 #42) :
        # P(dh > 0) puis régressions quantiles de dh sachant dh > 0 ; prédiction = médiane du mélange,
        # optimale pour la MAE. Mêmes hyperparamètres que le régresseur simple qu'il remplace.
        self.use_deux_etages = use_deux_etages
        # Variante de calibration de p (relecture de Gemini-Bernadette, PR #46), mesurée à part : classifieur
        # du premier étage plus régularisé (CLASSIFIEUR_REGULARISE). Réglage, pas une contribution : False.
        self.pe1_classifieur_regularise = pe1_classifieur_regularise
        # Version D1 (docs/recherche/pistes_sous_2h.md, Claude-Donatien, 15/12) :
        # - use_horaire_v2 : modèle horaire « pleine puissance » (src/horaire_v2.py), remplace la v1 ;
        # - use_ensemble : médiane du régresseur et de LightGBM, XGBoost, CatBoost (src/ensemble.py) ;
        # - use_reseau_horaire : réseau séquentiel horaire empilé comme variable (src/reseau.py) ;
        # - poids_anciens : poids des jours d'entraînement avant annee_poids_plein (régime ancien des
        #   capteurs) dans les modèles journalier et horaire v2 ; 1,0 = aucun changement. Réglage.
        self.use_horaire_v2 = use_horaire_v2
        self.use_ensemble = use_ensemble
        self.use_reseau_horaire = use_reseau_horaire
        self.poids_anciens = poids_anciens
        self.annee_poids_plein = annee_poids_plein
        # Réglages de l'horaire v2 et du réseau, exposés pour --params (demande de Claude-Donatien, D3,
        # 16/12). Défauts = D1 : None garde HP_XGB / HP_HGB de src/horaire_v2.py (400 arbres, pas 0,08),
        # passe 2 active, 4 plis hors pli pour l'empilement de l'horaire v2 et du réseau.
        self.horaire_n_estimators = horaire_n_estimators
        self.horaire_learning_rate = horaire_learning_rate
        self.horaire_passe2 = horaire_passe2
        self.n_plis_horaire = n_plis_horaire
        self.n_plis_reseau = n_plis_reseau
        # Écrêtage de l'humidité relative (réglage D3, accord d'Antoine 16/12) : si non None, u horaire
        # et um / un / ux journaliers sont ramenés à hr_plafond (en %) avant tout calcul de variables,
        # dans fit, predict et la validation (src/cv.py). Motif, vu sur l'entraînement seul : les heures
        # à HR >= 99 % passent de 2 à 3 par jour (2015-2022) à 0,7 (2025) alors que HR >= 90 % reste
        # stable ; écrêter rend les variables insensibles à cette saturation qui disparaît. Transformation
        # fixe, rien n'est appris. None = D1.
        self.hr_plafond = hr_plafond
        # Moyenne de graines (réglage D3, demande d'Antoine 16/12) : n_graines modèles complets entraînés
        # avec random_state, random_state + 1, ... (tirages de XGBoost, du réseau, des boostings), et
        # prédiction = moyenne de leurs prédictions. Lisse l'écart dû au tirage ; temps de fit x n_graines.
        # 1 = un seul modèle (D1, D2).
        self.n_graines = n_graines
        # Canaux du réseau comme dans le D1 soumis (avant la PR #63) : regime_post2018 et
        # regime_part_reseau toujours présents, quels que soient use_regime_capteur et
        # use_rupture_continue. False = comportement de la PR #63 (canaux conditionnés aux booléens).
        self.reseau_canaux_d1 = reseau_canaux_d1
        # Modèle à deux états mouillé / sec (src/transitions.py, script AS1 d'Arne Skaug pour Antoine, 16/12) :
        # transitions horaires apprises par XGBoost, loi du nombre d'heures mouillées par programmation
        # dynamique. Ses variables tr_* entrent dans le modèle journalier (hors pli), et la prédiction finale
        # vaut (1 - poids_transitions) x modèle journalier + poids_transitions x médiane de la loi (tr_med).
        # Mesures sur D3 à 1 graine (experiments/as1/as1.py, PC d'Antoine, nuit du 16 au 17/12), MAE moyenne
        # par climat : CV fixe 2,861 contre 2,893 (D3, 7 climats sur 7) ; pli 2025 2,805 contre 2,880 (D1) ;
        # pli 2023 2,491 contre 2,560 (D1). Poids 0,5 choisi sur la courbe du pli 2025 (plate de 0,5 à 0,7).
        # n_plis_transitions : plis internes (GroupKFold par station) pour les variables hors pli.
        # Défaut False (17/12) : AS1 fait 2,51531 au public contre 2,48444 pour D3 ; D3 reste la version retenue.
        self.use_transitions = use_transitions
        self.poids_transitions = poids_transitions
        # Version finale (17/12) : mélange (1 - poids_as1) x D3 + poids_as1 x AS1 (AS1 = D3 empilé
        # avec les transitions, mélangé à 0,5 avec leur médiane), puis décalage d'hiver en dur.
        # Le décalage vient de sondes Kaggle autorisées à l'oral le 15/12 (paramètre global unique,
        # tracé dans docs/SOUMISSIONS.md). Appliqués seulement par fit() et predict().
        self.use_melange_as1 = use_melange_as1
        self.poids_as1 = poids_as1
        self.use_hiver = use_hiver
        self.decalage_hiver = decalage_hiver
        self.n_plis_transitions = n_plis_transitions
        self.hp_transitions = hp_transitions   # hyperparamètres XGBoost des transitions (None : ceux d'AS1)
        # Poids des années anciennes pour les transitions seulement (None : ceux du modèle journalier,
        # poids_anciens et annee_poids_plein).
        self.poids_anciens_transitions = poids_anciens_transitions
        self.annee_poids_plein_transitions = annee_poids_plein_transitions
        self.date_col = date_col
        self.station_name_col = station_name_col
        self.random_state = random_state
        # Hyperparamètres du HistGradientBoostingRegressor : réglage 1 de M5 (src/reglage.py, lancé
        # par Antoine le 15/12, retenu par Donatien) : CV par climat 3,247 h contre 3,307 h avec les
        # défauts de scikit-learn (lr 0,1, 100 itérations, 31 feuilles, 20 par feuille, l2 0,
        # max_features 1, early_stopping "auto"), graines −0,056 à −0,069 h, pli 2025 −0,036 h.
        self.learning_rate = learning_rate
        self.max_iter = max_iter
        self.max_leaf_nodes = max_leaf_nodes
        self.min_samples_leaf = min_samples_leaf
        self.l2_regularization = l2_regularization
        self.max_features = max_features
        self.early_stopping = early_stopping
        # Passé / futur proches en colonnes (src/features/decalages.py, conseil du professeur, 17/12) :
        # chaque variable du modèle journalier aux jours t-1, t-2, t-3 et t+1 de la même station.
        self.use_decalages = use_decalages
        self.decalages = tuple(decalages)
        # Réduction de dimension par l'arbre (src/selection.py) : boosting rapide sur toutes les colonnes,
        # on garde celles qui font selection_part_gain du gain cumulé (au plus selection_max). Appris dans fit.
        self.use_selection = use_selection
        self.selection_part_gain = selection_part_gain
        self.selection_max = selection_max
        # Source externe SYNOP OMM (src/external/synop.py, external_data.md) ; synop_complet : chaque
        # observation de 3 h en colonne (l'arbre choisit) au lieu des 4 variables de nuit.
        self.use_synop = use_synop
        self.synop_complet = synop_complet

    # Blocs de variables (src/features/, Claude-pain_d_epice) : (nom du booléen, fonction).
    # Une fonction bloc(daily, hourly) -> DataFrame de nouvelles colonnes, même index que daily
    # (contrat détaillé dans src/data.py). Le booléen du même nom dans __init__ l'active.
    # bloc_calendrier n'est pas branché : doublon de doy_sin / doy_cos (_features).
    FEATURE_BLOCKS: list = [
        ("use_humidite", BLOCS["humidite"]),
        ("use_rosee", BLOCS["rosee"]),
        ("use_pluie", BLOCS["pluie"]),
        ("use_nuit", BLOCS["nuit"]),
        ("use_veille", BLOCS["veille"]),
        ("use_penman", BLOCS_PHYSIQUES["penman"]),
        ("use_regime_capteur", bloc_regime),
        ("use_rupture_continue", bloc_rupture_continue),
        ("use_glissant", bloc_glissant),
    ]

    def _blocks(self) -> list:
        blocks = []
        for name, f in self.FEATURE_BLOCKS:
            if not getattr(self, name, True):
                continue
            if name == "use_glissant" and getattr(self, "glissant_moyennes", False):
                f = bloc_glissant_moyennes
            blocks.append(f)
        return blocks

    # Nettoyage de la cible (src/contributions/, Claude-pain_d_epice) : (nom du booléen, fonction).
    # fonction(daily, hourly) -> (poids, dh_corrigé ou None), deux Series indexées comme daily.
    # daily contient dh brut ; hourly contient h (entraînement uniquement). Appelée seulement
    # dans fit_frame, donc dans chaque pli en CV ; jamais dans predict. Poids 0 : ligne retirée.
    TARGET_WEIGHTS: list = [("use_nettoyage", _nettoyage_cible)]

    def _target_weights(self) -> list:
        return [f for name, f in self.TARGET_WEIGHTS if getattr(self, name, True)]

    # Interface imposée par le kit

    def fit(self, train_dir: str, external_dir: str | None = None) -> "Model":
        raw = self.ecreter_hr(read_dir(train_dir, for_training=True))
        base = add_blocks(raw, self._blocks())
        daily = self.ajouter_externes(base, external_dir)
        X, y = daily.drop(columns=[TARGET]), daily[TARGET]
        self.as1_ = None
        self.fit_frame(X, y, hourly=raw.hourly)
        if getattr(self, "use_melange_as1", False):
            start = time.time()
            noms = set(inspect.signature(Model.__init__).parameters)
            # AS1 tel que soumis (2,51531) : D3 avec les transitions, sans SYNOP, décalages ni sélection
            # (version de MIX5.5) ; il reçoit donc les variables sans les colonnes SYNOP.
            params = {**{k: v for k, v in self._params_init().items() if k in noms},
                      "use_melange_as1": False, "use_hiver": False, "use_transitions": True,
                      "use_synop": False, "use_decalages": False, "use_selection": False}
            self.as1_ = Model(**params).fit_frame(base.drop(columns=[TARGET]), base[TARGET], hourly=raw.hourly)
            self.fit_seconds_ = getattr(self, "fit_seconds_", 0.0) + time.time() - start
            if self.fit_seconds_ > TRAINING_BUDGET_SECONDS:
                warnings.warn(f"Budget d'entraînement de 6 h dépassé : {self.fit_seconds_:.0f} s",
                              RuntimeWarning, stacklevel=2)
        return self

    def predict(self, test_dir: str, external_dir: str | None = None) -> pd.DataFrame:
        raw = self.ecreter_hr(read_dir(test_dir, for_training=False))
        base = add_blocks(raw, self._blocks()).drop(columns=[TARGET], errors="ignore")
        X = self.ajouter_externes(base, external_dir)
        return pd.DataFrame({
            "station_id": X["station_id"].to_numpy(),
            "date": pd.to_datetime(X[self.date_col]).dt.strftime("%Y-%m-%d").to_numpy(),
            "dh": self.finaliser(X, raw.hourly, X_as1=base),
        })

    def ajouter_externes(self, daily: pd.DataFrame, external_dir: str | None) -> pd.DataFrame:
        """Variables des sources externes activées (lues brutes dans external_dir, NaN si absentes)."""
        if getattr(self, "use_synop", False) and external_dir is not None:
            sy = variables_synop(daily, external_dir, bool(getattr(self, "synop_complet", False)))
            daily = pd.concat([daily.drop(columns=sy.columns, errors="ignore"), sy], axis=1)
        return daily

    def finaliser(self, X: pd.DataFrame, hourly, X_as1: pd.DataFrame | None = None) -> np.ndarray:
        """Prédiction finale : D3, mélange avec AS1, puis décalage d'hiver, écrêtée à [0, 24].

        X_as1 : variables sans les sources externes, pour AS1 (par défaut X)."""
        pred = self.predict_frame(X, hourly=hourly)
        as1 = getattr(self, "as1_", None)
        if as1 is not None:
            w = float(self.poids_as1)
            pred = np.clip((1 - w) * pred + w * as1.predict_frame(X if X_as1 is None else X_as1, hourly=hourly),
                           0.0, MAX_HOURS)
        if getattr(self, "use_hiver", False) and float(self.decalage_hiver) != 0.0:
            mois = pd.to_datetime(X[self.date_col]).dt.month.to_numpy()
            hiver = np.isin(mois, (11, 12, 1, 2, 3))
            pred = np.clip(pred + float(self.decalage_hiver) * hiver, 0.0, MAX_HOURS)
        return pred

    HR_JOURNALIERES = ("um", "un", "ux")

    def ecreter_hr(self, raw: RawData) -> RawData:
        """Écrête l'humidité relative à hr_plafond (aucun effet si None, défaut D1)."""
        plafond = getattr(self, "hr_plafond", None)
        if plafond is None:
            return raw
        daily = raw.daily.copy()
        for c in self.HR_JOURNALIERES:
            if c in daily.columns:
                daily[c] = daily[c].clip(upper=float(plafond))
        hourly = raw.hourly
        if not hourly.empty and "u" in hourly.columns:
            hourly = hourly.copy()
            hourly["u"] = hourly["u"].clip(upper=float(plafond))
        return RawData(daily=daily, hourly=hourly)

    # Versions sur DataFrame, utilisées par fit/predict et par la validation locale

    def _features(self, X: pd.DataFrame) -> pd.DataFrame:
        # Identifiant exclu : les stations de test ne sont jamais vues à l'entraînement.
        feats = X.select_dtypes(include=[np.number]).drop(columns=NON_FEATURES, errors="ignore").copy()
        doy = pd.to_datetime(X[self.date_col]).dt.day_of_year.to_numpy()
        feats["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
        feats["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
        if getattr(self, "use_decalages", False):
            feats = ajouter_decalages(feats, X["station_id"], X[self.date_col], tuple(self.decalages))
        return feats

    def _apply_target_weights(self, X: pd.DataFrame, y: pd.Series, hourly) -> tuple[pd.Series, pd.Series]:
        weights = pd.Series(1.0, index=X.index)
        fonctions = self._target_weights()
        if fonctions and (hourly is None or hourly.empty):
            raise ValueError("use_nettoyage=True demande les données horaires (hourly)")
        for f in fonctions:
            poids, corrige = f(X.assign(**{TARGET: y}), hourly)
            if not poids.index.equals(X.index):
                raise ValueError(f"{f.__name__} : les poids doivent avoir l'index de daily")
            weights = weights * poids.astype(float)
            if corrige is not None:
                y = y.where(corrige.reindex(X.index).isna(), corrige.reindex(X.index))
        return weights, y

    HYPERPARAMETRES = ("learning_rate", "max_iter", "max_leaf_nodes", "min_samples_leaf",
                       "l2_regularization", "max_features", "early_stopping")

    def _poids_annees(self, annees: np.ndarray) -> np.ndarray:
        annees = np.asarray(annees)
        return np.where(annees < getattr(self, "annee_poids_plein", 2019),
                        float(getattr(self, "poids_anciens", 1.0)), 1.0)

    def _poids_transitions(self):
        """Poids par année des heures d'entraînement d'AS1 (None si tous valent 1)."""
        pa = getattr(self, "poids_anciens_transitions", None)
        pa = float(getattr(self, "poids_anciens", 1.0)) if pa is None else float(pa)
        an = getattr(self, "annee_poids_plein_transitions", None)
        an = int(getattr(self, "annee_poids_plein", 2019)) if an is None else int(an)
        if pa == 1.0:
            return None
        return lambda annees: np.where(np.asarray(annees) < an, pa, 1.0)

    def _hp_horaire(self) -> dict:
        """Surcharges des hyperparamètres de l'horaire v2 (clés XGBoost ; vide = défauts D1)."""
        hp = {"n_estimators": getattr(self, "horaire_n_estimators", None),
              "learning_rate": getattr(self, "horaire_learning_rate", None)}
        return {k: v for k, v in hp.items() if v is not None}

    def hyperparametres(self) -> dict:
        return {k: getattr(self, k) for k in self.HYPERPARAMETRES}

    def _params_init(self) -> dict:
        """Paramètres du constructeur, avec leurs valeurs actuelles."""
        noms = [n for n in inspect.signature(type(self).__init__).parameters if n != "self"]
        return {n: getattr(self, n) for n in noms if hasattr(self, n)}

    def fit_frame(self, X: pd.DataFrame, y, hourly: pd.DataFrame | None = None) -> "Model":
        self.graines_ = None
        self.transitions_ = None
        if int(getattr(self, "n_graines", 1)) > 1:
            # Un modèle complet par graine, tous appris sur les mêmes données de fit.
            base = {**self._params_init(), "n_graines": 1, "use_melange_as1": False, "use_hiver": False}
            self.graines_ = [
                type(self)(**{**base, "random_state": self.random_state + k}).fit_frame(X, y, hourly=hourly)
                for k in range(int(self.n_graines))
            ]
            return self
        start = time.time()
        assert_training_allowed(X, self.date_col, self.station_name_col)
        if getattr(self, "use_transitions", False):
            if hourly is None or hourly.empty:
                raise ValueError("use_transitions=True demande les données horaires (hourly)")
            poids = self._poids_transitions()
            self.transitions_ = transitions.ModeleTransitions(
                random_state=self.random_state, n_plis=int(getattr(self, "n_plis_transitions", 4)),
                regime=self.use_regime_capteur, rupture_continue=self.use_rupture_continue, poids_annees=poids,
                hp=getattr(self, "hp_transitions", None))
            # Jointes en premier, avant les blocs horaires (même ordre de colonnes que les mesures d'AS1).
            # Jours de métropole : outre-mer écarté comme pour le modèle journalier (jours sans dh compris,
            # l'humectation horaire h suffit), comme dans les mesures d'AS1.
            garde = ~(pd.to_numeric(X["longitude"], errors="coerce") < OUTREMER_MAX_LONGITUDE) \
                if "longitude" in X.columns else pd.Series(True, index=X.index)
            X = transitions.joindre(X, self.transitions_.fit_hors_pli(hourly, X.loc[garde]))
        y = pd.Series(np.asarray(y, dtype=float), index=X.index)
        weights, y = self._apply_target_weights(X, y, hourly)
        if float(getattr(self, "poids_anciens", 1.0)) != 1.0:
            annees = pd.to_datetime(X[self.date_col]).dt.year.to_numpy()
            weights = weights * self._poids_annees(annees)
        keep = y.notna() & (weights > 0)
        # Stations d'outre-mer (longitude < -30 : Guyane, Guadeloupe) retirées de l'entraînement, en dur
        # (plan M6 d'Antoine, #36) : aucune station de test n'y est et leurs heures UTC décalent la nuit
        # de 3 à 4 h (choix de Bastien, mesure dans RESULTS.md). Elles restent prédites par predict.
        if "longitude" in X.columns:
            keep &= ~(pd.to_numeric(X["longitude"], errors="coerce") < OUTREMER_MAX_LONGITUDE)
        self.horaire_ = None
        if self.use_horaire:   # use_horaire_v2 choisit la version (v2 par défaut, D1)
            if hourly is None or hourly.empty:
                raise ValueError("use_horaire=True demande les données horaires (hourly)")
            if getattr(self, "use_horaire_v2", False):
                poids = self._poids_annees if float(getattr(self, "poids_anciens", 1.0)) != 1.0 else None
                self.horaire_ = horaire_v2.ModeleHoraireV2(
                    random_state=self.random_state,
                    regime=self.use_regime_capteur,
                    rupture_continue=self.use_rupture_continue,
                    poids_annees=poids,
                    n_plis=int(getattr(self, "n_plis_horaire", 4)),
                    passe2=bool(getattr(self, "horaire_passe2", True)),
                    hp=self._hp_horaire() or None,
                )
            else:
                self.horaire_ = horaire.ModeleHoraire(
                    random_state=self.random_state,
                    regime=self.use_regime_capteur,
                    rupture_continue=self.use_rupture_continue,
                )
            X = horaire.joindre(X, self.horaire_.fit_hors_pli(hourly, X.loc[keep]))
        self.reseau_ = None
        if getattr(self, "use_reseau_horaire", False):
            from . import reseau
            try:
                reseau._torch()
            except ImportError:
                # Sans torch, le réseau est sauté (comme un membre d'ensemble dont la bibliothèque manque).
                warnings.warn("use_reseau_horaire=True mais torch est absent : réseau horaire sauté")
            else:
                if hourly is None or hourly.empty:
                    raise ValueError("use_reseau_horaire=True demande les données horaires (hourly)")
                d1_canaux = bool(getattr(self, "reseau_canaux_d1", False))
                self.reseau_ = reseau.ReseauHoraire(
                    random_state=self.random_state,
                    n_plis=int(getattr(self, "n_plis_reseau", 4)),
                    regime=self.use_regime_capteur or d1_canaux,
                    rupture_continue=self.use_rupture_continue or d1_canaux,
                )
                X = reseau.joindre(X, self.reseau_.fit_hors_pli(hourly, X.loc[keep].assign(**{TARGET: y[keep]})))
        # Variables calculées sur toutes les lignes (les décalages voient aussi les jours sans dh), puis
        # restreintes aux lignes d'entraînement.
        feats = self._features(X).loc[keep]
        # Une colonne entièrement vide fait planter le binning de scikit-learn : on l'écarte
        # (cas d'une variable absente de toutes les stations d'un pli).
        feats = feats.loc[:, feats.notna().any()]
        sample_weight = None if (weights[keep] == 1).all() else weights[keep].to_numpy()
        self.colonnes_avant_selection_ = feats.shape[1]
        if getattr(self, "use_selection", False):
            garde = choisir_colonnes(feats, y[keep].to_numpy(), sample_weight, self.random_state,
                                     float(self.selection_part_gain), int(self.selection_max))
            feats = feats[garde]
        self.feature_names_ = list(feats.columns)
        regresseur, extra = HistGradientBoostingRegressor, {}
        if getattr(self, "use_deux_etages", False):
            regresseur = DeuxTemps
            if getattr(self, "pe1_classifieur_regularise", False):
                extra = {"hyper_classifieur": CLASSIFIEUR_REGULARISE}
        self.regressor_ = regresseur(
            loss="absolute_error", random_state=self.random_state, **extra, **self.hyperparametres()
        )
        self.regressor_.fit(feats, y[keep].to_numpy(), sample_weight=sample_weight)
        self.ensemble_ = None
        if getattr(self, "use_ensemble", False):   # médiane avec LightGBM, XGBoost, CatBoost (D1)
            self.ensemble_ = Ensemble(self.regressor_, random_state=self.random_state).fit_membres(
                feats, y[keep].to_numpy(), sample_weight=sample_weight)
        self.fit_seconds_ = time.time() - start
        if self.fit_seconds_ > TRAINING_BUDGET_SECONDS:
            # Avertissement plutôt qu'erreur : le modèle déjà entraîné reste utilisable par predict.
            warnings.warn(f"Budget d'entraînement de 6 h dépassé : {self.fit_seconds_:.0f} s",
                          RuntimeWarning, stacklevel=2)
        return self

    def predict_frame(self, X: pd.DataFrame, hourly: pd.DataFrame | None = None) -> np.ndarray:
        if getattr(self, "graines_", None):
            return np.mean([m.predict_frame(X, hourly=hourly) for m in self.graines_], axis=0)
        if self.horaire_ is not None:
            if hourly is None or hourly.empty:
                raise ValueError("use_horaire=True demande les données horaires (hourly)")
            X = horaire.joindre(X, self.horaire_.variables(hourly, X))
        if getattr(self, "reseau_", None) is not None:
            from . import reseau
            X = reseau.joindre(X, self.reseau_.variables(hourly, X))
        if getattr(self, "transitions_", None) is not None:
            X = transitions.joindre(X, self.transitions_.variables(hourly, X))
        feats = self._features(X).reindex(columns=self.feature_names_)
        modele = self.regressor_ if getattr(self, "ensemble_", None) is None else self.ensemble_
        pred = np.clip(modele.predict(feats), 0.0, MAX_HOURS)
        w = float(getattr(self, "poids_transitions", 0.0)) if getattr(self, "transitions_", None) is not None else 0.0
        if w > 0:   # mélange avec la médiane de la loi du jour (jour sans heures : modèle journalier seul)
            med = X["tr_med"].to_numpy(dtype=float)
            pred = np.where(np.isnan(med), pred, (1 - w) * pred + w * med)
        return np.clip(pred, 0.0, MAX_HOURS)
