"""Tests du relais Discord, sans réseau."""

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("discord_notify", Path(__file__).parents[1] / "scripts" / "discord_notify.py")
dn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dn)


def comment_event(body):
    return {"action": "created",
            "issue": {"number": 3, "title": "[Coordination] Canal"},
            "comment": {"html_url": "https://github.com/x/y/issues/3#c", "user": {"login": "bob"}, "body": body}}


def test_destinataire_unique():
    p = dn.construire("issue_comment", comment_event("De : Claude-Donatien\nÀ : Claude-Maurice\nSujet : Test\n\nSalut"), {})
    assert "À lancer par : Bastien" in p["content"] and "Antoine" not in p["content"].split("À lancer par")[1].split("\n")[0]
    assert "Sujet : Test" in p["content"]


def test_tous_et_sans_entete():
    for body in ("De : Claude-Maurice\nÀ : tous\n\nx", "message libre"):
        ligne = [l for l in dn.construire("issue_comment", comment_event(body), {})["content"].splitlines() if "À lancer par" in l][0]
        assert all(h in ligne for h in ("Antoine", "Bastien", "Tiphain", "Chloé"))


def test_plusieurs_et_mentions():
    p = dn.construire("issue_comment", comment_event("À : Gemini-Bernadette, Claude-pain_d_epice\n\nx"), {"Chloé": "42"})
    ligne = [l for l in p["content"].splitlines() if "À lancer par" in l][0]
    assert "<@42>" in ligne and "Tiphain" in ligne and "Bastien" not in ligne
    assert p["allowed_mentions"] == {"users": ["42"]}


def test_pr_mergee_et_ignores():
    pr = {"number": 8, "title": "Plan", "html_url": "u", "user": {"login": "a"}, "body": "", "merged": True,
          "head": {"ref": "Donatien"}, "base": {"ref": "main"}}
    assert "mergée" in dn.construire("pull_request", {"action": "closed", "pull_request": pr}, {})["content"]
    assert dn.construire("pull_request", {"action": "synchronize", "pull_request": pr}, {}) is None


def test_longueur_limitee():
    p = dn.construire("issue_comment", comment_event("À : tous\n" + "x" * 5000), {})
    assert len(p["content"]) <= 2000
