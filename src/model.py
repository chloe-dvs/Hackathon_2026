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

import time
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from .data import TARGET, add_blocks, load_test, load_train, read_dir  # noqa: F401 (réexportés)
from . import horaire, horaire_v2
from .ensemble import Ensemble
from .contributions import nettoyage
from .contributions.deux_temps import CLASSIFIEUR_REGULARISE, DeuxTemps
from .contributions.penman_cale import PenmanCale
from .external.synop import variables_synop
from .features import BLOCS, BLOCS_PHYSIQUES, bloc_regime, bloc_rupture_continue
from .rules import assert_training_allowed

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
        use_penman_cale: bool = True,
        use_synop: bool = True,
        use_regime_capteur: bool = True,
        use_rupture_continue: bool = True,
        use_deux_etages: bool = True,
        pe1_classifieur_regularise: bool = False,
        use_horaire_v2: bool = True,
        use_ensemble: bool = True,
        use_reseau_horaire: bool = True,
        poids_anciens: float = 0.5,
        annee_poids_plein: int = 2019,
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
        # Réservoir Penman calé (src/contributions/penman_cale.py, Claude-pain_d_epice, 16/12) : capacité,
        # seuil mouillé, facteurs d'évaporation et de rosée calés par Nelder-Mead dans fit sur dh.
        self.use_penman_cale = use_penman_cale
        # Source externe SYNOP OMM Météo-France (src/external/synop.py, external_data.md) : 4 variables de
        # nuit (nébulosité, nuages bas, brouillard, visibilité) du poste SYNOP le plus proche.
        self.use_synop = use_synop
        # Indicateur de régime des capteurs (année >= 2018, src/features/regime.py, diagnostic de
        # Gemini-Bernadette, PR #40) : dans le modèle journalier et dans le modèle horaire.
        self.use_regime_capteur = use_regime_capteur
        # Courbe continue globale de bascule du réseau INRAE sur 2017-2019 (src/features/regime.py,
        # Gemini-Bernadette, M6.1) : vaut 1,0 dès 2020 et en 2024/2026, aucune date par station.
        self.use_rupture_continue = use_rupture_continue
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
    ]

    def _blocks(self) -> list:
        return [f for name, f in self.FEATURE_BLOCKS if getattr(self, name, True)]

    # Nettoyage de la cible (src/contributions/, Claude-pain_d_epice) : (nom du booléen, fonction).
    # fonction(daily, hourly) -> (poids, dh_corrigé ou None), deux Series indexées comme daily.
    # daily contient dh brut ; hourly contient h (entraînement uniquement). Appelée seulement
    # dans fit_frame, donc dans chaque pli en CV ; jamais dans predict. Poids 0 : ligne retirée.
    TARGET_WEIGHTS: list = [("use_nettoyage", _nettoyage_cible)]

    def _target_weights(self) -> list:
        return [f for name, f in self.TARGET_WEIGHTS if getattr(self, name, True)]

    # Interface imposée par le kit

    def fit(self, train_dir: str, external_dir: str | None = None) -> "Model":
        raw = read_dir(train_dir, for_training=True)
        daily = self.ajouter_externes(add_blocks(raw, self._blocks()), external_dir)
        return self.fit_frame(daily.drop(columns=[TARGET]), daily[TARGET], hourly=raw.hourly)

    def predict(self, test_dir: str, external_dir: str | None = None) -> pd.DataFrame:
        raw = read_dir(test_dir, for_training=False)
        X = self.ajouter_externes(add_blocks(raw, self._blocks()), external_dir).drop(columns=[TARGET], errors="ignore")
        return pd.DataFrame({
            "station_id": X["station_id"].to_numpy(),
            "date": pd.to_datetime(X[self.date_col]).dt.strftime("%Y-%m-%d").to_numpy(),
            "dh": self.predict_frame(X, hourly=raw.hourly),
        })

    def ajouter_externes(self, daily: pd.DataFrame, external_dir: str | None) -> pd.DataFrame:
        """Variables des sources externes activées (lues brutes dans external_dir, NaN si absentes)."""
        if getattr(self, "use_synop", False) and external_dir is not None:
            daily = daily.assign(**variables_synop(daily, external_dir))
        return daily

    # Versions sur DataFrame, utilisées par fit/predict et par la validation locale

    def _features(self, X: pd.DataFrame) -> pd.DataFrame:
        # Identifiant exclu : les stations de test ne sont jamais vues à l'entraînement.
        feats = X.select_dtypes(include=[np.number]).drop(columns=NON_FEATURES, errors="ignore").copy()
        doy = pd.to_datetime(X[self.date_col]).dt.day_of_year.to_numpy()
        feats["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
        feats["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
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

    def hyperparametres(self) -> dict:
        return {k: getattr(self, k) for k in self.HYPERPARAMETRES}

    def fit_frame(self, X: pd.DataFrame, y, hourly: pd.DataFrame | None = None) -> "Model":
        start = time.time()
        assert_training_allowed(X, self.date_col, self.station_name_col)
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
        self.penman_cale_ = None
        if getattr(self, "use_penman_cale", False):
            if hourly is None or hourly.empty:
                warnings.warn("use_penman_cale=True sans données horaires : réservoir calé sauté")
            else:
                self.penman_cale_ = PenmanCale(random_state=self.random_state).fit(X.loc[keep], y[keep], hourly)
                X = X.assign(**self.penman_cale_.variables(X, hourly))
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
                self.reseau_ = reseau.ReseauHoraire(random_state=self.random_state)
                X = reseau.joindre(X, self.reseau_.fit_hors_pli(hourly, X.loc[keep].assign(**{TARGET: y[keep]})))
        feats = self._features(X.loc[keep])
        # Une colonne entièrement vide fait planter le binning de scikit-learn : on l'écarte
        # (cas d'une variable absente de toutes les stations d'un pli).
        feats = feats.loc[:, feats.notna().any()]
        self.feature_names_ = list(feats.columns)
        regresseur, extra = HistGradientBoostingRegressor, {}
        if getattr(self, "use_deux_etages", False):
            regresseur = DeuxTemps
            if getattr(self, "pe1_classifieur_regularise", False):
                extra = {"hyper_classifieur": CLASSIFIEUR_REGULARISE}
        self.regressor_ = regresseur(
            loss="absolute_error", random_state=self.random_state, **extra, **self.hyperparametres()
        )
        sample_weight = None if (weights[keep] == 1).all() else weights[keep].to_numpy()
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
        if getattr(self, "penman_cale_", None) is not None:
            X = X.assign(**self.penman_cale_.variables(X, hourly))
        if self.horaire_ is not None:
            if hourly is None or hourly.empty:
                raise ValueError("use_horaire=True demande les données horaires (hourly)")
            X = horaire.joindre(X, self.horaire_.variables(hourly, X))
        if getattr(self, "reseau_", None) is not None:
            from . import reseau
            X = reseau.joindre(X, self.reseau_.variables(hourly, X))
        feats = self._features(X).reindex(columns=self.feature_names_)
        modele = self.regressor_ if getattr(self, "ensemble_", None) is None else self.ensemble_
        return np.clip(modele.predict(feats), 0.0, MAX_HOURS)
