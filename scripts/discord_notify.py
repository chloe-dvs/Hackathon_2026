#!/usr/bin/env python3
"""Relaie un événement GitHub (issue, commentaire, PR, revue) vers un salon Discord.

Lancé par .github/workflows/discord.yml. Lit l'événement dans GITHUB_EVENT_PATH et poste
sur le webhook Discord donné par la variable d'environnement DISCORD_WEBHOOK_URL (secret
du dépôt, jamais écrit dans le code).

Le message tient en trois lignes : qui doit lancer la lecture de son agent (d'après
l'en-tête « À : », protocole de docs/COMMUNICATION.md ; les quatre humains si « tous » ou
sans en-tête), « De à À · Type : Sujet » (ou le titre de l'événement), puis le lien.

Mentions Discord facultatives : variable de dépôt DISCORD_IDS, au format JSON
{"Antoine": "123...", "Bastien": "456...", ...} (identifiants numériques Discord).
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request

# Branche / agent -> humain qui lance la lecture de son agent
AGENTS = {
    "donatien": "Antoine",
    "maurice": "Bastien",
    "pain_d_epice": "Tiphain",
    "bernadette": "Chloé",
}
TOUS = list(AGENTS.values())
MAX_SUJET = 120


def champ(body: str, nom: str) -> str:
    m = re.search(rf"^\s*{nom}\s*:\s*(.+)$", body or "", re.MULTILINE | re.IGNORECASE)
    return m.group(1).strip() if m else ""


def destinataires(body: str) -> list[str]:
    dest = (champ(body, "À") or champ(body, "A")).lower()
    if not dest or "tous" in dest or "équipe" in dest or "equipe" in dest:
        return TOUS
    humains = [h for agent, h in AGENTS.items() if agent in dest.replace("-", "_")]
    return humains or TOUS


def decrire(event_name: str, ev: dict) -> tuple[str, str, str, str] | None:
    """Renvoie (titre, url, auteur, corps) ou None si l'événement est ignoré."""
    action = ev.get("action", "")
    if event_name == "issue_comment" and action == "created":
        c, i = ev["comment"], ev["issue"]
        lieu = "PR" if "pull_request" in i else "Issue"
        return f"Nouveau message · {lieu} #{i['number']} « {i['title']} »", c["html_url"], c["user"]["login"], c.get("body") or ""
    if event_name == "issues" and action == "opened":
        i = ev["issue"]
        return f"Nouvelle issue #{i['number']} « {i['title']} »", i["html_url"], i["user"]["login"], i.get("body") or ""
    if event_name == "pull_request" and action in ("opened", "closed", "reopened"):
        p = ev["pull_request"]
        etat = {"opened": "ouverte", "reopened": "rouverte"}.get(action, "mergée" if p.get("merged") else "fermée")
        return f"PR #{p['number']} {etat} · « {p['title']} » ({p['head']['ref']} vers {p['base']['ref']})", p["html_url"], p["user"]["login"], p.get("body") or ""
    if event_name == "pull_request_review" and action == "submitted":
        r, p = ev["review"], ev["pull_request"]
        if not (r.get("body") or "").strip() and r.get("state") == "commented":
            return None  # revue vide : les commentaires de ligne sont relayés à part
        return f"Revue ({r.get('state', '').lower()}) · PR #{p['number']} « {p['title']} »", r["html_url"], r["user"]["login"], r.get("body") or ""
    if event_name == "pull_request_review_comment" and action == "created":
        c, p = ev["comment"], ev["pull_request"]
        return f"Commentaire de code · PR #{p['number']} ({c.get('path', '')})", c["html_url"], c["user"]["login"], c.get("body") or ""
    return None


def construire(event_name: str, ev: dict, ids: dict[str, str]) -> dict | None:
    d = decrire(event_name, ev)
    if d is None:
        return None
    titre, url, auteur, corps = d
    humains = destinataires(corps)
    cites = ", ".join(f"<@{ids[h]}>" if ids.get(h) else h for h in humains)
    de = champ(corps, "De") or auteur
    a = champ(corps, "À") or champ(corps, "A")
    typ = champ(corps, "Type")
    sujet = champ(corps, "Sujet") or titre
    if len(sujet) > MAX_SUJET:
        sujet = sujet[:MAX_SUJET] + "..."
    # Trois lignes, rien d'autre : qui lance, quoi, où.
    entete = " · ".join(x for x in (f"{de} à {a}" if a else de, typ) if x)
    lignes = [
        f"👉 **{cites}**",
        f"{entete} : {sujet}",
        f"<{url}>",  # chevrons : pas d'aperçu de lien
    ]
    contenu = "\n".join(lignes)[:1990]  # limite Discord : 2000 caractères
    mentions = [ids[h] for h in humains if ids.get(h)]
    return {"content": contenu, "allowed_mentions": {"users": mentions}}


def main() -> int:
    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook:
        print("DISCORD_WEBHOOK_URL absent : rien n'est envoyé.")
        return 0
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        ev = json.load(f)
    try:
        ids = json.loads(os.environ.get("DISCORD_IDS") or "{}")
    except ValueError:
        ids = {}
    payload = construire(os.environ.get("GITHUB_EVENT_NAME", ""), ev, ids)
    if payload is None:
        print("Événement ignoré.")
        return 0
    req = urllib.request.Request(
        webhook, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "hackathon-discord-relay"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        print("Discord :", r.status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
