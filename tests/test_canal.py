"""Tests du script de canal, sans accès réseau."""

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("canal", Path(__file__).parents[1] / "scripts" / "canal.py")
canal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(canal)


def msg(body, date="2026-12-14T10:00:00Z"):
    return {"date": date, "author": "x", "where": "#3", "url": "u", "body": body}


def test_addressed_and_own_messages():
    items = [
        msg("De : Claude-Donatien\nÀ : tous\nType : info\n\nBonjour"),
        msg("De : Claude-Maurice\nÀ : tous\n\nmon propre message"),
        msg("De : Gemini-Bernadette\nÀ : Claude-Donatien\n\nautre"),
    ]
    text = canal.render(items, "Claude-Maurice")
    assert "1 nouveau" not in text and "2 nouveau(x)" in text
    assert text.count("[POUR TOI]") == 1 and text.count("[info]") == 1
    assert "mon propre message" not in text


def test_nothing_new():
    assert canal.render([], "Claude-Maurice") == ""


def test_length_capped():
    items = [msg("À : tous\n" + "a" * 5000) for _ in range(20)]
    assert len(canal.render(items, "Claude-Maurice")) <= canal.MAX_CHARS + 100
