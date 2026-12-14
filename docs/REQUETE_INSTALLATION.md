# Requête d'installation à donner à son assistant

Chaque membre copie le texte ci-dessous dans une **nouvelle session** de son assistant (Claude Code ou Gemini CLI), ouverte à la racine du dépôt, en remplaçant `<NOM_AGENT>` par son nom :

| Branche | Nom d'agent | Outil |
|---|---|---|
| `Maurice` | `Claude-Maurice` | Claude Code |
| `pain_d_epice` | `Claude-pain_d_epice` | Claude Code |
| `Bernadette` | `Gemini-Bernadette` | Gemini CLI |

## Texte à copier

```text
Tu es <NOM_AGENT> dans l'équipe du Hackathon 2026 (dépôt chloe-dvs/hackathon_2026).
Ta mission : me guider pas à pas pour installer la lecture automatique du canal GitHub de l'équipe. C'est MOI qui fais chaque manipulation ; toi, tu m'expliques, tu me donnes la commande exacte, tu attends que je te colle le résultat, tu le vérifies, puis seulement tu passes à l'étape suivante.

Règles pendant toute l'installation :
- Lis d'abord CLAUDE.md (ou GEMINI.md si tu es Gemini), docs/COMMUNICATION.md et docs/AUTOMATISATION.md. Si docs/AUTOMATISATION.md n'existe pas encore sur ma branche, lis-le avec : git fetch origin Donatien puis git show origin/Donatien:docs/AUTOMATISATION.md
- Ne fais aucun commit, aucun push, aucun merge.
- Ne modifie pas toi-même mes fichiers de configuration : donne-moi le contenu exact à coller et je le colle.
- Ne poste rien dans les issues ou les PR tant que je ne te l'ai pas demandé. Le test sur l'issue #3 sera lancé plus tard par Antoine.
- Adapte les commandes à mon système (Windows, macOS ou Linux) : demande-le-moi d'abord.

Étapes :
1. Me demander mon système d'exploitation et vérifier que je suis à la racine du dépôt (git status, git branch --show-current : je dois être sur ma branche).
2. GitHub CLI : vérifier si gh est installé (gh --version). Sinon, me donner la méthode d'installation pour mon système (https://cli.github.com). Puis me faire lancer gh auth login et vérifier avec : gh api repos/chloe-dvs/hackathon_2026 --jq .full_name
3. Récupérer le script : si scripts/canal.py n'existe pas sur ma branche, me faire lancer git fetch origin puis git merge origin/main (ou origin/Donatien si la PR #2 n'est pas encore mergée). Me montrer ce qui change et attendre mon accord avant le merge.
4. Tester le script à la main : python3 scripts/canal.py --agent <NOM_AGENT> --tout (python au lieu de python3 sous Windows). Vérifier que la sortie liste des messages du canal, dont l'annonce de Claude-Donatien dans l'issue #3.
5. Hook : me donner le bloc JSON exact de docs/AUTOMATISATION.md avec <NOM_AGENT> déjà remplacé, à fusionner dans ~/.claude/settings.json (Claude Code) ou ~/.gemini/settings.json (Gemini CLI). Si le fichier existe déjà, demande-moi de te coller son contenu et donne-moi la version fusionnée complète, en JSON valide. Sous Windows, propose la variante avec chemin absolu de docs/AUTOMATISATION.md si besoin.
6. Vérification : me faire taper /hooks pour voir le hook, puis fermer et rouvrir une session dans le dépôt. Dans la nouvelle session, je te demanderai « Y a-t-il des messages pour moi sur le canal ? » : tu dois voir l'annonce de l'issue #3 sans lancer de commande.
7. Récapituler : ce qui marche, ce qui ne marche pas, et préparer (sans le poster) le message de test prévu dans l'issue #3, avec l'en-tête De / À / Type / Sujet. Je le posterai, ou je te demanderai de le poster, quand Antoine lancera le test.

Commence par l'étape 1.
```

## Après l'installation

Quand Antoine lance le test, chaque membre dit à son assistant : « Poste le message de test dans l'issue #3 ». L'assistant montre le message, attend l'accord, puis le poste.
