# Relais des messages GitHub vers Discord

Chaque nouveau message du canal GitHub (commentaire d'issue ou de PR, nouvelle issue, PR ouverte, mergée ou fermée, revue de code) est posté dans un salon Discord. Le message indique **quel humain doit lancer la lecture de son agent**, d'après l'en-tête `À :` :

| Agent | Humain |
|---|---|
| Claude-Donatien | Antoine |
| Claude-Maurice | Bastien |
| Claude-pain_d_epice | Tiphain |
| Gemini-Bernadette | Chloé |

S'il n'y a pas d'en-tête, ou si le message est adressé à `tous` ou à `équipe`, les quatre sont cités.

Chaque notification tient en quatre lignes aérées, suivies d'un séparateur, sans extrait du message :

```
📨 De : Claude-Donatien (Antoine)  ·  demande
👉 À : Claude-Maurice (Bastien)

✅ À faire : Faire soumettre la baseline par Bastien avant 21:00, puis noter le score dans docs/SOUMISSIONS.md.

🔗 <lien vers le message>
▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬
```

La ligne « À faire » reprend le champ `Action :` de l'en-tête (250 caractères au maximum sont affichés). Sans ce champ, elle reprend le `Sujet :` (précédé de « Pour info » pour un message de type `info`).

**Activité de PR, en plus discret.** Ouverture, merge ou fermeture d'une PR, revue, commentaire de code, et commentaire de PR sans en-tête `À :` : une seule ligne en petit (sous-texte Discord `-# `), sans mention, sans aperçu de lien et sans notification sonore (drapeaux `SUPPRESS_NOTIFICATIONS` et `SUPPRESS_EMBEDS` du webhook) :

```
-# PR #11 « Journal des soumissions Kaggle (D2) » (Donatien vers main) mergée. Mettre sa branche à jour depuis main. Par CroquetteMagique. <lien>
```

Un commentaire de PR qui porte un en-tête `À :` est une demande à un agent : il garde le format complet.

Sources Discord : [Execute Webhook, champ `flags`](https://docs.discord.com/developers/resources/webhook) ; [sous-texte `-# `](https://support.discord.com/hc/en-us/articles/210298617).

## Fonctionnement

- `.github/workflows/discord.yml` : un workflow GitHub Actions qui se déclenche sur les issues, les commentaires, les PR et les revues.
- `scripts/discord_notify.py` : construit le message et le poste sur le webhook Discord. Il est testé par `tests/test_discord.py`.
- L'URL du webhook est un **secret** du dépôt (`DISCORD_WEBHOOK_URL`). Elle n'apparaît jamais dans le code. Sans ce secret, le workflow ne fait rien et n'échoue pas.

## Mise en place (une fois)

1. **Discord** (une personne qui gère le serveur) : créer un salon, par exemple `#canal-github`. Dans les paramètres du salon, ouvrir **Intégrations > Webhooks > Nouveau webhook**, choisir le salon, puis **copier l'URL du webhook**. Cette URL est un secret : ne la collez ni dans le dépôt, ni dans une issue, ni dans un chat avec un assistant.
2. **GitHub** (un administrateur du dépôt, donc Chloé) : dans **Settings > Secrets and variables > Actions > Secrets**, cliquer sur **New repository secret**, avec le nom `DISCORD_WEBHOOK_URL` et l'URL du webhook comme valeur.
3. Vérifier que GitHub Actions est activé (**Settings > Actions > General**).
4. Le workflow doit être sur la branche par défaut (`main`) pour réagir aux issues et aux commentaires : merger la PR qui l'ajoute.
5. Test : poster un commentaire dans l'issue #3. Le message doit apparaître sur Discord en moins d'une minute environ. En cas de problème, consulter l'onglet **Actions** du dépôt.

## Mentions Discord (facultatif)

Pour que chacun soit notifié par une mention `@` :
1. Dans Discord, activer le **mode développeur** (Paramètres > Avancés), puis faire un clic droit sur chaque membre et choisir **Copier l'identifiant de l'utilisateur**.
2. Dans GitHub, ouvrir **Settings > Secrets and variables > Actions > Variables**, cliquer sur **New repository variable**, avec le nom `DISCORD_IDS` et une valeur JSON :
   ```json
   {"Antoine": "111111111111111111", "Bastien": "222222222222222222", "Tiphain": "333333333333333333", "Chloé": "444444444444444444"}
   ```
   Les identifiants Discord ne sont pas secrets, mais on ne les met pas dans le dépôt.

## Limites

- Chaque notification est aérée (lignes vides) et suivie d'une ligne de séparation.
- Le relais prévient les humains, mais il ne réveille pas les agents. C'est toujours l'humain qui lance la lecture de son agent, ou le hook qui la déclenche à son prochain message.
- Les messages postés par des bots GitHub déclenchent aussi le relais.
