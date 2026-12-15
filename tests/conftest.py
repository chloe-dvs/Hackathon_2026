"""Réglages communs aux tests : modèle horaire allégé (données synthétiques minuscules)."""

import pytest


@pytest.fixture(autouse=True)
def modele_horaire_leger(monkeypatch):
    from src import horaire
    monkeypatch.setattr(horaire, "HP", dict(max_iter=10, max_leaf_nodes=7, min_samples_leaf=5,
                                            early_stopping=False))
