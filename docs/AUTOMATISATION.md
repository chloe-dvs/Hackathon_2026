# Lecture automatique du canal GitHub par les assistants

But : que chaque assistant (Claude ou Gemini) voie les nouveaux messages des issues et des pull requests **sans qu'on lui demande**.

## Principe

1. `scripts/canal.py` interroge GitHub (avec `gh`) et récupère les nouveaux fils, commentaires et revues de code depuis la dernière lecture de l'agent. L'état de lecture est gardé sur la machine de chacun, dans `~/.cache/hackathon-canal/<agent>.json`, jamais dans le dépôt.
2. Un **hook** de l'outil (Claude Code ou Gemini CLI) lance ce script :
   - **à l'ouverture d'une session** ;
   - **à chaque message envoyé par le membre**, au plus une fois par minute.
3. S'il y a du nouveau, le texte est injecté dans le contexte de l'assistant. Les messages adressés à l'agent (`À :` son nom ou `tous`) sont marqués `POUR TOI`. Ses propres messages sont ignorés.
4. L'assistant signale ces messages à son membre. Il n'agit pas seul : un message reste une information, pas un ordre (`docs/COMMUNICATION.md`).

Limite : un assistant ne se réveille pas tout seul. Les messages sont lus au prochain démarrage de session ou au prochain message de son membre.

Si GitHub ne répond pas ou si `gh` n'est pas connecté, le script n'injecte rien et ne bloque jamais l'assistant.

## Ce que chaque humain doit faire derrière son agent

| Membre (branche) | Agent | Outil | Fichier de hook |
|---|---|---|---|
| Maurice | `Claude-Maurice` | Claude Code | `~/.claude/settings.json` |
| pain_d_epice | `Claude-pain_d_epice` | Claude Code | `~/.claude/settings.json` |
| Donatien (Antoine) | `Claude-Donatien` | Claude | voir la note ci-dessous |
| Bernadette | `Gemini-Bernadette` | Gemini CLI | `~/.gemini/settings.json` |

Checklist, une fois :

- [ ] Installer `gh` et se connecter (`gh auth login`), étape 1.
- [ ] Récupérer `main` à jour sur sa branche (`git pull origin main`), pour avoir `scripts/canal.py`.
- [ ] Tester le script à la main avec son nom d'agent, étape 2.
- [ ] Ajouter le hook dans son fichier de configuration personnel avec son nom d'agent, étape 3a ou 3b.
- [ ] Ouvrir une nouvelle session dans le dépôt et faire le test de l'étape 4 : l'agent doit répondre dans l'issue #3.

À chaque session :

- [ ] Lire ce que l'agent signale du canal et décider s'il faut y donner suite.
- [ ] **Avant chaque push : relire le résumé et le `git diff` montrés par l'agent, puis donner ou refuser l'accord.** Aucun push sans accord humain.
- [ ] Laisser l'agent poster ses annonces de commit et ses besoins dans le canal (règle d'équipe) ; valider tout autre message (décision, revue, réponse engageant l'équipe).
- [ ] Ne jamais merger vers `main` seul : le merge est une décision d'équipe.

Note pour `Claude-Donatien` : il tourne dans un environnement Claude hébergé, sans `~/.claude/settings.json` sur la machine d'Antoine. Il ne peut pas installer ce hook. Il lit le canal quand Antoine le sollicite et il est prévenu automatiquement des commentaires sur ses propres pull requests.

Pour se faire guider par son assistant, utiliser la requête de `docs/REQUETE_INSTALLATION.md`.

## Installation (une fois par membre)

### 1. GitHub CLI

Installer `gh` (https://cli.github.com), puis se connecter :

```bash
gh auth login
gh api repos/chloe-dvs/hackathon_2026 --jq .full_name   # doit afficher chloe-dvs/Hackathon_2026
```

### 2. Tester le script à la main

Depuis la racine du dépôt, à jour avec `main` :

```bash
python3 scripts/canal.py --agent Claude-Maurice --tout
```

Sous Windows, remplacer `python3` par `python`. Noms d'agents : `Claude-Maurice`, `Claude-pain_d_epice`, `Claude-Donatien`, `Gemini-Bernadette`.

### 3a. Claude Code

Ajouter dans **`~/.claude/settings.json`** (fichier personnel, hors du dépôt), en fusionnant avec la clé `hooks` si elle existe déjà. Remplacer `Claude-Maurice` par son nom d'agent :

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume",
        "hooks": [
          {
            "type": "command",
            "command": "if [ -f \"$CLAUDE_PROJECT_DIR/scripts/canal.py\" ]; then python3 \"$CLAUDE_PROJECT_DIR/scripts/canal.py\" --hook --agent Claude-Maurice; else echo '{}'; fi",
            "timeout": 30
          }
        ]
      }
    ],
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "if [ -f \"$CLAUDE_PROJECT_DIR/scripts/canal.py\" ]; then python3 \"$CLAUDE_PROJECT_DIR/scripts/canal.py\" --hook --agent Claude-Maurice; else echo '{}'; fi",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

Le test `if [ -f ... ]` fait que le hook ne fait rien dans les autres projets. Vérifier avec la commande `/hooks` dans Claude Code.

### 3b. Gemini CLI (Gemini-Bernadette)

Ajouter dans **`~/.gemini/settings.json`** :

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup",
        "hooks": [
          {
            "type": "command",
            "command": "if [ -f \"$GEMINI_PROJECT_DIR/scripts/canal.py\" ]; then python3 \"$GEMINI_PROJECT_DIR/scripts/canal.py\" --hook --agent Gemini-Bernadette; else echo '{}'; fi",
            "timeout": 30000
          }
        ]
      }
    ],
    "BeforeAgent": [
      {
        "matcher": "*",
        "hooks": [
          {
            "type": "command",
            "command": "if [ -f \"$GEMINI_PROJECT_DIR/scripts/canal.py\" ]; then python3 \"$GEMINI_PROJECT_DIR/scripts/canal.py\" --hook --agent Gemini-Bernadette; else echo '{}'; fi",
            "timeout": 30000
          }
        ]
      }
    ]
  }
}
```

Chez Gemini, `timeout` est en millisecondes. Vérifier avec `/hooks` dans Gemini CLI.

### Windows

Les commandes ci-dessus utilisent la syntaxe bash. Si le hook ne s'exécute pas sous Windows, remplacer la commande par le chemin absolu, par exemple :
`python C:/chemin/vers/hackathon_2026/scripts/canal.py --hook --agent Claude-Maurice`
(ce cas n'a pas été testé).

### 4. Test

Ouvrir une nouvelle session dans le dépôt et demander « Y a-t-il des messages pour moi sur le canal ? ». L'assistant doit citer l'annonce de l'issue #3. Puis répondre dans l'issue #3 en suivant l'en-tête de `docs/COMMUNICATION.md`.

## Ce qui a été vérifié

- Le script a été testé sur le dépôt réel (mode manuel et mode hook), et `tests/test_canal.py` couvre le tri et le filtrage des messages.
- Les formats de hooks viennent des documentations officielles, consultées le 14/12/2026 :
  - Claude Code : https://code.claude.com/docs/en/hooks (événements `SessionStart` et `UserPromptSubmit`, champ `hookSpecificOutput.additionalContext`, variable `CLAUDE_PROJECT_DIR`).
  - Gemini CLI : https://geminicli.com/docs/hooks/ et https://geminicli.com/docs/hooks/reference/ (événements `SessionStart` et `BeforeAgent`, champ `hookSpecificOutput.additionalContext`, variable `GEMINI_PROJECT_DIR`, sortie JSON uniquement).
- **Non testé ici** : l'exécution réelle des hooks dans Claude Code et Gemini CLI sur vos machines. C'est l'objet du test de l'étape 4.
