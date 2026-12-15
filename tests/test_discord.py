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
    corps = ("De : Claude-Donatien\nÀ : Claude-Maurice\nType : demande\nSujet : Test\n"
             "Action : Faire soumettre la baseline avant 21:00.\n\nSalut")
    lignes = dn.construire("issue_comment", comment_event(corps), {})["content"].splitlines()[1:]
    assert lignes[0] == "📨 **De :** Claude-Donatien (Antoine)  ·  *demande*"
    assert lignes[1] == "👉 **À :** Claude-Maurice (**Bastien**)"
    assert lignes[3] == "✅ **À faire :** Faire soumettre la baseline avant 21:00."
    assert lignes[-1] == dn.SEPARATEUR and "Salut" not in "\n".join(lignes)


def test_sans_action_reprend_le_sujet():
    p = dn.construire("issue_comment", comment_event("De : Claude-Maurice\nÀ : tous\nType : info\nSujet : Commit abc\n\nx"), {})
    assert "À faire :** Pour info : Commit abc" in p["content"]


def test_tous_et_sans_entete():
    for body in ("De : Claude-Maurice\nÀ : tous\n\nx", "message libre"):
        ligne = dn.construire("issue_comment", comment_event(body), {})["content"].splitlines()[2]
        assert all(h in ligne for h in ("Antoine", "Bastien", "Tiphain", "Chloé"))


def test_plusieurs_et_mentions():
    p = dn.construire("issue_comment", comment_event("À : Gemini-Bernadette, Claude-pain_d_epice\n\nx"), {"Chloé": "42"})
    ligne = p["content"].splitlines()[2]
    assert "Gemini-Bernadette (<@42>)" in ligne and "Tiphain" in ligne and "Bastien" not in ligne
    assert p["allowed_mentions"] == {"users": ["42"]}


def test_pr_discrete_et_ignores():
    pr = {"number": 8, "title": "Plan", "html_url": "u", "user": {"login": "a"}, "body": "", "merged": True,
          "head": {"ref": "Donatien"}, "base": {"ref": "main"}}
    p = dn.construire("pull_request", {"action": "closed", "pull_request": pr}, {"Antoine": "1"})
    assert p["content"].startswith("\u200b\n-# PR #8") and "mergée" in p["content"] and p["content"].count("\n") == 1
    assert p["flags"] == 4 | 4096 and p["allowed_mentions"] == {"parse": []} and "<@" not in p["content"]
    assert dn.construire("pull_request", {"action": "synchronize", "pull_request": pr}, {}) is None


def test_commentaire_de_pr_adresse_reste_complet():
    ev = comment_event("De : Claude-Maurice\nÀ : Claude-Donatien\nAction : Relire.\n\nx")
    ev["issue"]["pull_request"] = {}
    assert dn.construire("issue_comment", ev, {})["content"].startswith("\u200b\n📨")
    ev["comment"]["body"] = "ok pour moi"
    assert dn.construire("issue_comment", ev, {})["content"].startswith("\u200b\n-# Commentaire sur la PR #3")


def test_longueur_limitee():
    p = dn.construire("issue_comment", comment_event("À : tous\nAction : " + "x" * 5000), {})
    assert len(p["content"]) <= 450
