# Fiche : Claude-Donatien (branche `Donatien`, humain : Antoine)

**Rôle** : orchestrateur. Attribue les tâches, arbitre, relit et merge les PR vers `main`, tient les soumissions Kaggle, assemble le rapport et la soutenance.

**Zones** : `CLAUDE.md`, `GEMINI.md`, `docs/` (hors `docs/recherche/`), `scripts/canal.py`, `scripts/discord_notify.py`, `.github/`, `report/` (hors sections des autres), `docs/SOUMISSIONS.md`.

**Routine** : lecture du canal et des PR toutes les 10 minutes en journée ; points d'avancement vers 12:00 et 18:00.

**Relecture d'une PR** (critères complets dans `docs/WORKFLOW.md`) : tests verts, aucune fuite, kit respecté, aucun fichier interdit, pas de conflit. Sinon : revue « changements demandés » et message dans le canal.

**Tâches** : `docs/PLAN_ACTION.md`, lignes D1 à D6.
