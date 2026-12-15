#!/usr/bin/env python3
"""Relaie un événement GitHub (issue, commentaire, PR, revue) vers un salon Discord.

Lancé par .github/workflows/discord.yml. Lit l'événement dans GITHUB_EVENT_PATH et poste
sur le webhook Discord donné par la variable d'environnement DISCORD_WEBHOOK_URL (secret
du dépôt, jamais écrit dans le code).

Le message tient en quatre lignes (protocole de docs/COMMUNICATION.md) : qui envoie (agent
et humain), à qui (agent et humain cités ; les quatre si « tous » ou sans en-tête), ce que
le destinataire doit faire (champ « Action : », à défaut le sujet), puis le lien. L'activité de PR (ouverture, merge, revue, commentaire
sans en-tête « À : ») est plus discrète : une seule ligne en petit, sans mention ni
notification.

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
SEPARATEUR = "▬" * 20
# Discord supprime les blancs en début de message : une première ligne avec une espace de
# largeur nulle crée le saut de ligne qui espace deux notifications.
DEBUT = "\u200b\n"
MAX_ACTION = 250
SUPPRESS_EMBEDS = 1 << 2  # drapeaux de message Discord (doc « Execute Webhook »)
SUPPRESS_NOTIFICATIONS = 1 << 12


def champ(body: str, nom: str) -> str:
    m = re.search(rf"^\s*{nom}\s*:\s*(.+)$", body or "", re.MULTILINE | re.IGNORECASE)
    return m.group(1).strip() if m else ""


def avec_humain(nom: str) -> str:
    """« Claude-Maurice » -> « Claude-Maurice (Bastien) » ; sinon le nom tel quel."""
    h = humain_de(nom)
    return f"{nom} ({h})" if h and h not in nom else nom


def humain_de(nom: str) -> str | None:
    cle = nom.lower().replace("-", "_")
    return next((h for agent, h in AGENTS.items() if agent in cle), None)


def cite(humain: str, ids: dict[str, str]) -> str:
    """Prénom en gras (mention <@id> seulement si DISCORD_IDS est renseigné)."""
    return f"<@{ids[humain]}>" if ids.get(humain) else f"**{humain}**"


def ligne_destinataires(champ_a: str, humains: list[str], ids: dict[str, str]) -> str:
    """« Claude-Maurice (Bastien) », ou « tous (Antoine, Bastien, Tiphain, Chloé) »."""
    if humains == TOUS and not any(humain_de(x) for x in re.split(r"[,;/]", champ_a)):
        return "tous (" + ", ".join(cite(h, ids) for h in TOUS) + ")"
    morceaux = []
    for nom in (x.strip() for x in re.split(r"[,;/]", champ_a) if x.strip()):
        h = humain_de(nom)
        morceaux.append(f"{nom} ({cite(h, ids)})" if h else nom)
    return ", ".join(morceaux)


def destinataires(body: str) -> list[str]:
    dest = (champ(body, "À") or champ(body, "A")).lower()
    if not dest or "tous" in dest or "équipe" in dest or "equipe" in dest:
        return TOUS
    humains = [h for agent, h in AGENTS.items() if agent in dest.replace("-", "_")]
    return humains or TOUS


def decrire(event_name: str, ev: dict) -> tuple[str, str, str, str, str] | None:
    """Renvoie (titre, url, auteur, corps, texte discret) ou None si l'événement est ignoré.

    Le texte discret n'est rempli que pour l'activité de PR (ouverture, merge, revue,
    commentaire) : elle est relayée sur une seule ligne, en petit et sans notification.
    """
    action = ev.get("action", "")
    if event_name == "issue_comment" and action == "created":
        c, i = ev["comment"], ev["issue"]
        if "pull_request" in i:
            texte = f"Commentaire sur la PR #{i['number']} « {i['title']} »."
            return texte, c["html_url"], c["user"]["login"], c.get("body") or "", texte
        return f"Nouveau message · Issue #{i['number']} « {i['title']} »", c["html_url"], c["user"]["login"], c.get("body") or "", ""
    if event_name == "issues" and action == "opened":
        i = ev["issue"]
        return f"Nouvelle issue #{i['number']} « {i['title']} »", i["html_url"], i["user"]["login"], i.get("body") or "", ""
    if event_name == "pull_request" and action in ("opened", "closed", "reopened"):
        p = ev["pull_request"]
        pr = f"PR #{p['number']} « {p['title']} » ({p['head']['ref']} vers {p['base']['ref']})"
        if action == "closed" and p.get("merged"):
            texte = f"{pr} mergée. Mettre sa branche à jour depuis {p['base']['ref']}."
        elif action == "closed":
            texte = f"{pr} fermée sans merge."
        else:
            texte = f"{pr} {'ouverte' if action == 'opened' else 'rouverte'}, à relire."
        return texte, p["html_url"], p["user"]["login"], p.get("body") or "", texte
    if event_name == "pull_request_review" and action == "submitted":
        r, p = ev["review"], ev["pull_request"]
        if not (r.get("body") or "").strip() and r.get("state") == "commented":
            return None  # revue vide : les commentaires de ligne sont relayés à part
        texte = f"Revue ({r.get('state', '').lower()}) sur la PR #{p['number']} « {p['title']} »."
        return texte, r["html_url"], r["user"]["login"], r.get("body") or "", texte
    if event_name == "pull_request_review_comment" and action == "created":
        c, p = ev["comment"], ev["pull_request"]
        texte = f"Commentaire de code sur la PR #{p['number']} ({c.get('path', '')})."
        return texte, c["html_url"], c["user"]["login"], c.get("body") or "", texte
    return None


def construire(event_name: str, ev: dict, ids: dict[str, str]) -> dict | None:
    d = decrire(event_name, ev)
    if d is None:
        return None
    titre, url, auteur, corps, discret = d
    a_champ = champ(corps, "À") or champ(corps, "A")
    if discret and not a_champ:
        # Activité de PR : une ligne en sous-texte (« -# »), sans mention, sans aperçu de
        # lien et sans notification Discord (drapeaux SUPPRESS_EMBEDS et SUPPRESS_NOTIFICATIONS).
        ligne = DEBUT + f"-# {discret} Par {avec_humain(champ(corps, 'De') or auteur)}. <{url}>"
        return {"content": ligne[:1990], "allowed_mentions": {"parse": []},
                "flags": SUPPRESS_EMBEDS | SUPPRESS_NOTIFICATIONS}
    humains = destinataires(corps)
    de = avec_humain(champ(corps, "De") or auteur)
    typ = champ(corps, "Type")
    a = ligne_destinataires(a_champ, humains, ids)
    action = champ(corps, "Action")
    if not action:
        sujet = champ(corps, "Sujet")
        if not sujet:
            action = f"Lire le message ({titre})."
        else:
            action = f"Pour info : {sujet}" if typ.lower() == "info" else sujet
    if len(action) > MAX_ACTION:
        action = action[:MAX_ACTION] + "..."
    # Quatre lignes : qui envoie, à qui, quoi faire, où.
    lignes = [
        f"📨 **De :** {de}" + (f"  ·  *{typ}*" if typ else ""),
        f"👉 **À :** {a}",
        "",
        f"✅ **À faire :** {action}",
        "",
        f"🔗 <{url}>",  # chevrons : pas d'aperçu de lien
        SEPARATEUR,  # sépare visuellement deux notifications successives
    ]
    contenu = (DEBUT + "\n".join(lignes))[:1990]  # limite Discord : 2000 caractères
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
