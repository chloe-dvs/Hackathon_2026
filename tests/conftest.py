"""Réglages communs aux tests : modèle horaire allégé (données synthétiques minuscules)."""

import pytest


@pytest.fixture(autouse=True)
def modele_horaire_leger(monkeypatch):
    from src import horaire
    monkeypatch.setattr(horaire, "HP", dict(max_iter=10, max_leaf_nodes=7, min_samples_leaf=5,
                                            early_stopping=False))
    # Version D1 : modèle horaire v2, ensemble et réseau allégés pour les tests.
    from src import ensemble, horaire_v2, reseau
    monkeypatch.setattr(horaire_v2, "HP_XGB", {**horaire_v2.HP_XGB, "n_estimators": 5, "max_leaves": 7})
    monkeypatch.setattr(horaire_v2, "HP_HGB", {**horaire_v2.HP_HGB, "max_iter": 5, "max_leaf_nodes": 7,
                                               "min_samples_leaf": 5})
    monkeypatch.setattr(ensemble, "HP_LGBM", {**ensemble.HP_LGBM, "n_estimators": 5, "num_leaves": 7})
    monkeypatch.setattr(ensemble, "HP_XGB", {**ensemble.HP_XGB, "n_estimators": 5, "max_leaves": 7})
    monkeypatch.setattr(ensemble, "HP_CAT", {**ensemble.HP_CAT, "iterations": 5, "depth": 3})
    monkeypatch.setattr(reseau, "HP", {**reseau.HP, "epoques": 1, "largeur": 8})
