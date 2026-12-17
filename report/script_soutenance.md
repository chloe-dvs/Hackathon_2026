# Script de soutenance (10 min à 4) & Préparation aux questions du jury (15 min)

> **Support utilisé** : `report/soutenance_hackathon_2026.pptx` (15 diapos + 3 annexes, mergé sur `main` via PR #81).
> **Rythme cible** : **10 min 00** (≈ 1 350 mots au débit naturel d'environ 135 mots/min), découpées en **4 prises de parole de 2 min 30** alignées sur le rôle réel de chacun dans le projet, avec transitions fluides entre intervenants.

---

## Répartition de la parole (4 × 2 min 30)

| Intervenant | Rôle dans le projet | Diapos | Durée | Cœur du message pour le jury |
|---|---|---|---:|---|
| **1. Bastien** | Pipeline, validation, fiabilité & anti-fuite | **1 à 4** | 2 min 30 | Comment on a abordé le projet (protocole miroir, zéro fuite, seuil anti-bruit) |
| **2. Chloé** | Veille physique, audit données & rupture 2018 | **5 à 7** | 2 min 30 | Comment l'audit physique des données a guidé les choix (4 corrections, rupture 2018, base horaire) |
| **3. Tiphain** | Variables, contributions originales & ablations | **8 à 11** | 2 min 30 | La méthode : architecture, **3 contributions originales** et **étude d'ablation** |
| **4. Antoine** | Orchestration, arbitrages, assemblage & bilan | **12 à 15** | 2 min 30 | Démarche scientifique (échecs, leçons, assemblage final, coût/bénéfice et limites) |

---

## PARTIE 1 — Bastien (Diapos 1 à 4 · 2 min 30)
*Thème : Comment nous avons abordé le projet — problème, enjeux et protocole anti-fuite.*

### Diapo 1 — Titre *(15 s)*
> Bonjour à toutes et à tous. Nous sommes Antoine Cassé, Tiphain Collet, Chloé Desvignes et Bastien Moriconi. Pendant ces quatre jours, nous avons cherché à répondre à une question très concrète posée par l'INRAE AgroClim : à partir de mesures météo standards, **combien d'heures par jour une feuille reste-t-elle mouillée sur une station météo que le modèle n'a jamais vue ?**

### Diapo 2 — Démarche générale *(15 s)*
> Avant de vous montrer nos modèles, voici notre fil rouge en cinq étapes : comprendre le problème et verrouiller l'évaluation, auditer les données, bâtir une base simple, développer nos trois contributions validées par ablation, puis tirer les leçons de nos échecs. Notre principe a été strict : **chaque idée est mesurée avec le même protocole, et gardée uniquement si son gain dépasse le bruit de mesure**.

### Diapo 3 — Le problème concret *(55 s)*
> Pourquoi prédire la durée d'humectation foliaire, notée `dh` ? Parce qu'une feuille mouillée longtemps déclenche les maladies cryptogamiques comme le mildiou ou la tavelure, alors que très peu de stations mesurent directement cette variable.
>
> Regardez l'exemple réel à Villenave-d'Ornon : la rosée mouille la feuille toute la nuit jusqu'à 9 h, le soleil la sèche en journée, puis la pluie du soir la remouille. Au total, le capteur mesure environ 15 heures d'humectation.
>
> Nous disposons de **39 stations** pour apprendre — dont 35 en France métropolitaine et 4 outre-mer — et nous devons prédire **14 stations métropolitaines jamais vues**, réparties sur **7 climats**, pendant **deux années jamais vues : 2024 et 2026**. C'est donc un double défi de généralisation : spatiale et temporelle.

### Diapo 4 — Protocole de validation et règle anti-bruit *(1 min 05)*
> Pour aborder le projet avec rigueur scientifique, nous avons commencé par **verrouiller deux choses avant tout modèle**.
>
> D'abord, **zéro fuite de données** : des vérifications bloquantes dès la lecture des fichiers interdisent à toute station de test ou aux années 2024 et 2026 d'entrer dans l'entraînement.
>
> Ensuite, une **validation miroir du concours** : nous utilisons une validation croisée en **5 plis par stations entières** — jamais des jours tirés au hasard — pour que chaque station évaluée soit 100 % inconnue. Nous mesurons la **MAE moyenne équilibrée sur les 7 climats** de Joly et al. (2010), ces climats servant uniquement à calculer le score, jamais en entrée. Et nous rejouons l'exercice en cachant en plus toute l'année **2025**, puis **2023**, pour imiter 2024 et 2026.
>
> Enfin, nous avons mesuré le bruit naturel entre partitions : **`σ = 0,008 h`**. Nous avons donc fixé à l'avance un **seuil anti-bruit à `0,02 h`** (environ 2,5 fois ce bruit), exigé sur au moins **5 climats sur 7** sans recul sur 2025 ni 2023 — et `0,05 h` pour accepter une source externe.
>
> Je laisse la parole à Chloé, qui va vous montrer comment l'audit physique des données a orienté toute la suite de notre méthode.

---

## PARTIE 2 — Chloé (Diapos 5 à 7 · 2 min 30)
*Thème : Comment nous avons trouvé nos idées grâce à l'audit physique des données.*

### Diapo 5 — Quatre corrections des données avant d'apprendre *(1 min 00)*
> Merci Bastien. Avant de compliquer les algorithmes, nous avons inspecté en détail la physique et la qualité des fichiers INRAE, ce qui nous a conduits à **quatre corrections structurantes**.
>
> Premièrement, **les unités et le temps** : dans les fichiers horaires, le vent était en km/h et le rayonnement en joules par cm² et par heure. Les convertir en unités internationales — m/s et W/m² — était indispensable pour tout calcul physique fiable. Nous avons aussi vérifié que les relevés sont en heure fixe sans changement d'heure, et que le capteur actinothermique `i5`, placé à 50 cm du sol, est quasi complet.
>
> Deuxièmement, **la pluie du jour** : `dh` est mesurée de minuit à minuit, mais la pluie du fichier journalier est cumulée de 6 h à 6 h le lendemain. Nous avons donc recalculé la pluie directement à partir des 24 heures, ce qui est un levier majeur (`−0,106 h` avec les variables de pluie).
>
> Troisièmement, **l'outre-mer** : les 4 stations tropicales, absentes du jeu de test, sont retirées de l'entraînement pour recentrer le modèle sur les 35 stations métropolitaines.
>
> Quatrièmement, **les capteurs en panne** : plus de 3 500 jours restent bloqués à zéro pendant au moins un mois d'affilée, y compris sous la pluie. Plutôt que de jeter ces journées météo, nous réduisons leur poids dans l'entraînement (`0,1` si bloqué, `0,4` si sec sous la pluie), tout en évaluant toujours sur les données brutes.

### Diapo 6 — La rupture instrumentale de 2018 *(50 s)*
> En analysant les données année par année, nous avons fait notre découverte la plus marquante sur le jeu de données.
>
> Sur ce graphique, la courbe bleu foncé est `dh`, l'humectation mesurée, et la courbe bleu-vert est un témoin météo indépendant : le nombre d'heures par jour où l'air dépasse 90 % d'humidité. Avant 2018, `dh` est environ 3 heures en dessous de ce témoin. À partir de 2018, `dh` bondit brutalement et rejoint le témoin — un saut de près de **+3 heures par jour dans 33 stations sur 34** — alors que l'air n'est pas devenu plus humide ! C'est la preuve d'un changement de capteur ou de calibration sur le réseau.
>
> Supprimer 2015–2018 dégradait le modèle par manque d'historique. Nous avons donc conservé toutes les années en ajoutant un simple indicateur binaire **`année ≥ 2018`** (qui vaut 1 en 2024 et 2026) et un poids réduit avant 2019. Sans aucun paramètre appris, cette correction fait chuter la MAE de **`−0,157 h`** en validation croisée et **`−0,092 h`** sur 2025.

### Diapo 7 — Modèle initial et passage à l'échelle horaire *(40 s)*
> Pour mesurer nos progrès sur une base saine, nous sommes partis d'un repère physique simple (compter les heures très humides : `4,05 h` d'erreur), puis d'un premier gradient boosting sur les seules variables journalières du kit : entraîné en **26 secondes**, il atteint `3,48 h` en local et **`3,31 h`** au classement public.
>
> Dès notre première étape d'ingénierie — résumer les 24 heures de la journée (nuit, rosée, pluie, humidité, veille) et sous-pondérer les capteurs bloqués — le score public tombe à **`2,90 h`**, soit **−0,41 h** d'un coup. Cette étape nous a donné une conviction claire : le signal déterminant se joue à l'échelle de l'heure.
>
> Je passe la parole à Tiphain pour vous présenter notre architecture complète, nos trois contributions originales et leur étude d'ablation.

---

## PARTIE 3 — Tiphain (Diapos 8 à 11 · 2 min 30)
*Thème : La méthode — architecture, 3 contributions originales et étude d'ablation (le cœur noté par le jury).*

### Diapo 8 — Architecture à trois niveaux *(35 s)*
> Merci Chloé. Voici l'architecture de notre modèle retenu, conçue en trois niveaux complémentaires.
>
> Au **niveau 1**, les mesures horaires alimentent nos **trois contributions originales**, issues de trois paradigmes différents : un modèle physique sans paramètre, un gradient boosting horaire, et un réseau de neurones séquentiel sur 48 heures. Point technique essentiel : leurs sorties sont toujours calculées **hors pli par station** en entraînement pour garantir zéro fuite de la cible horaire `h`.
>
> Au **niveau 2**, le modèle journalier traite explicitement les 27 % de jours secs en deux étapes — d'abord la probabilité que la feuille soit mouillée, puis sa durée — pour prédire la médiane du mélange, optimale pour la MAE. Il est combiné par médiane avec LightGBM, XGBoost et CatBoost.
>
> Au **niveau 3**, on moyenne **3 tirages aléatoires** pour stabiliser les prédictions.

### Diapo 9 — Contribution 1 : le réservoir physique de Penman-Monteith *(40 s)*
> Notre **première contribution** est un modèle physique pur. L'humidité de l'air seule ne dit pas si de l'eau reste encore sur la feuille après la pluie ou la rosée. Nous simulons donc heure par heure un petit réservoir d'eau de `0,30 mm` : la pluie et la rosée le remplissent, l'évaporation de Penman-Monteith le vide.
>
> L'originalité exploite une richesse spécifique du réseau INRAE : l'indice actinothermique `i5` à +50 cm du sol, qui mesure directement le refroidissement nocturne et permet d'estimer la rosée **sans aucune donnée externe de nébulosité**. Sur notre journée exemple, la simulation prédit 14 heures contre 15 mesurées, avec **zéro paramètre appris**. Nous avons même testé de calibrer ses paramètres dans `fit`, ce qui a dégradé 2023 de `+0,028 h` : la physique pure généralise mieux et ne coûte que quelques secondes de calcul.

### Diapo 10 — Contributions 2 et 3 : prédire chaque heure, puis sommer *(45 s)*
> Puisque `dh` est exactement la somme des 24 heures `h` fournies en entraînement, nos deux autres contributions descendent directement à l'échelle de l'heure, passant de 124 000 jours à plus de **3 millions d'heures** d'exemples.
>
> La **contribution 2** est un **XGBoost horaire en deux passes**. La première prédit chaque heure avec des décalages et cumuls continus jusqu'à 24 h (sans jamais traverser de trou de données) et la hauteur astronomique du soleil. La seconde passe injecte les prédictions des heures voisines pour capter la persistance du mouillage et du séchage.
>
> La **contribution 3** est un **réseau séquentiel compact Conv1D + BiGRU** qui lit d'un bloc 48 heures continues — la veille et le jour J — avec une perte combinant directement la MAE sur `dh` et l'entropie croisée horaire. Pour répondre au risque classique de sur-apprentissage du deep learning sur 35 stations, nous lui avons masqué la latitude et la longitude, et l'avons jugé uniquement sur des stations inédites.

### Diapo 11 — Étude d'ablation *(30 s)*
> Pour mesurer la valeur réelle de chaque contribution, nous avons réalisé une **étude d'ablation** : on retire une seule brique, on réentraîne tout le pipeline, et on mesure de combien l'erreur remonte.
>
> - Retirer le **réservoir physique** coûte **`+0,026 h`** toutes années et **`+0,050 h`** sur 2025, avec un gain dans les **7 climats sur 7**.
> - Retirer le **boosting horaire v2** (revenir à la v1) coûte **`+0,023 h`** toutes années et **`+0,037 h`** sur 2025.
> - Retirer le **réseau 48 h** coûte **`+0,034 h`** toutes années (6 climats sur 7), et en toute transparence **`+0,017 h`** sur 2025, juste sous notre seuil de `0,02 h` — cohérent avec la prudence nécessaire sur les réseaux profonds.
>
> Je laisse maintenant Antoine conclure sur nos échecs, nos arbitrages scientifiques, l'assemblage final et le bilan coût/bénéfice.

---

## PARTIE 4 — Antoine (Diapos 12 à 15 · 2 min 30)
*Thème : Démarche scientifique (ce qui a échoué), assemblage final, rapport coût/bénéfice et limites.*

### Diapo 12 — Ce qui n'a pas marché *(40 s)*
> Merci Tiphain. Une démarche scientifique se juge aussi à ce que l'on rejette. Toutes ces pistes semblaient prometteuses, mais aucune n'a franchi notre seuil de `0,02 h` — ni `0,05 h` pour les sources externes.
>
> Côté **données externes**, après avoir exclu dès le jour 1 la base Météo-France `BASE/HOR` qui contenait une mesure d'humectation interdite (`DHUMEC`), nous avons testé ERA5, NASA POWER et les résumés SYNOP : la meilleure (ERA5) plafonne à `−0,018 h`, car le capteur local `i5` en dit déjà plus qu'une grille de plusieurs kilomètres.
>
> De même, recaler les hygromètres, ajouter des contraintes monotones, les jours voisins seuls (`AS2`), ou tester GPBoost, EBM et ExtraTrees n'ont apporté aucun gain solide.

### Diapo 13 — Trois échecs qui ont fait progresser notre méthode *(45 s)*
> Trois échecs en particulier nous ont appris autant que nos réussites :
> 1. **Meilleur en local, pire au public** : une version avec variables glissantes gagnait `−0,078 h` sur 2025 mais perdait `+0,089 h` au public. L'enquête a révélé un bug de code qui privait le réseau de l'information sur la rupture de 2018 — **leçon : auditer le code avant de croire un score**.
> 2. **Un gain venu du passé** : filtrer certaines stations-années gagnait `−0,051 h` toutes années, mais perdait `+0,009 h` sur 2025 : le gain ne portait que sur les anciens capteurs 2015–2018 — **leçon : toujours valider sur une année récente cachée**.
> 3. **Le piège du hasard** : des variables croisées gagnaient `−0,015 h` sur un premier tirage, mais `+0,004 h` sur le second (bruit de graine `±0,012 h`) — **leçon : toujours rejouer sur plusieurs tirages**.

### Diapo 14 — Assemblage final et transparence *(35 s)*
> En fin de projet, nous avons combiné notre modèle retenu **D3** (`2,484 h` au public) avec un modèle différent suivant l'état mouillé/sec d'heure en heure (**AS1**, moins bon seul à `2,515 h`, mais aux erreurs complémentaires), plus une **correction hivernale globale de `+0,83 h`** de novembre à mars — un seul paramètre global, réglé dans le cadre de l'exception orale autorisée le 15 décembre, codé en dur dans `predict()` sans jamais toucher à `fit()`.
>
> Ce mélange sans donnée externe (**MIX1**) atteint **`2,445 h`** au public. Notre version finale (**MIX5.5**), qui ajoute les observations SYNOP complètes toutes les 3 heures, les jours voisins et la sélection de variables, atteint **`2,430 h`**, 6e au classement. En toute transparence, sa validation locale va dans le bon sens aux deux plis (**`−0,029 h`** sur 2025 sur 5 climats sur 7 et **`−0,011 h`** sur 2023 sur 3 climats sur 7), mais reste sous notre seuil externe de `0,05 h` : nous assumons clairement ce qui relève du protocole strict et ce qui est retenu sur le score public.

### Diapo 15 — Bilan, coût/bénéfice et limites *(30 s)*
> Pour conclure : nous avons réduit l'erreur publique de **3,31 h à 2,43 h**, soit **−27 %**, avec une excellente cohérence entre validation locale et classement Kaggle.
>
> Sur le **rapport coût/bénéfice** : notre modèle intermédiaire **M6** obtient déjà `2,57 h` — près de **89 % du gain** — en seulement **3 minutes 45 sur CPU**, c'est le meilleur compromis frugal pour un déploiement opérationnel. Passer à **D3** demande environ 37 minutes sur GPU (et ≈ 4 h sur CPU seul, sous le budget de 6 h) pour aller chercher les derniers dixièmes d'heure.
>
> Enfin, notre principale limite est physique : le modèle écrase les extrêmes (`+1,8 h` sur les jours secs, `−7 h` sur les jours à 24 h), car deux stations sous la même météo peuvent diverger à cause de leur capteur propre. La piste la plus prometteuse pour l'avenir n'est donc pas de complexifier le modèle, mais de caractériser l'état du capteur de chaque station.
>
> Merci pour votre attention, nous sommes prêts pour vos questions !

---

## Banque de 12 questions types du jury 2IA (pour les 15 min de Q&R)

> **Conseil d'équipe** : pendant les 15 minutes de questions, répartissez-vous les réponses et n'hésitez pas à projeter les **Annexes 16, 17 et 18**.

### A. Démarche scientifique & genèse des idées

**Q1. Comment avez-vous trouvé vos 3 contributions originales ?** *(→ Chloé ou Tiphain)*
> Tout est parti de la lecture physique des données et de la littérature. La littérature (Sentelhas 2006, Bregaglio 2011) montre que Penman-Monteith bloque d'habitude faute de nébulosité nocturne : notre audit a révélé que les stations INRAE disposent du capteur `i5` (+50 cm), ce qui a donné la **Contribution 1**. Constater ensuite que `dh` égale exactement la somme des 24 heures `h` nous a menés au **boosting horaire v2** (**Contribution 2**) puis au **réseau séquentiel 48 h** (**Contribution 3**) pour capturer la dynamique continue condensation → séchage.

**Q2. Pourquoi dites-vous que votre démarche est scientifique et pas du « bricolage Kaggle » ?** *(→ Bastien ou Antoine)*
> Pour trois raisons concrètes : (1) nous avons fixé le protocole anti-fuite et le seuil anti-bruit (`0,02 h = 2,5 σ`) **avant** de tester nos modèles ; (2) nous avons formulé des hypothèses réfutables et rejeté plus de quinze pistes sur preuve chiffrée *(Annexe 18)*, y compris des pistes coûteuses comme ERA5, GPBoost ou Penman calibré ; (3) nous avons analysé nos propres bugs et divergences (`D2.1`, station-année) au lieu de choisir aveuglément au score public.

**Q3. Votre modèle final (MIX5.5) utilise SYNOP alors qu'il n'a pas passé votre seuil de 0,05 h : n'est-ce pas une contradiction ?** *(→ Antoine ou Tiphain)*
> C'est justement un point que nous assumons en toute transparence. Notre socle validé scientifiquement est **D3** (`2,484 h` public, `2,893 h` CV) puis **MIX1** (`2,445 h`), sans aucune donnée externe. Dans les dernières heures du hackathon, la version détaillée de SYNOP combinée aux décalages journaliers et à la sélection de variables (**MIX5.5**) a amélioré le score public (`2,430 h`) et va dans le même sens aux deux plis cachés (**`−0,029 h`** sur 2025, 5 climats sur 7 ; **`−0,011 h`** sur 2023, 3 climats sur 7), tout en restant sous notre seuil externe de `0,05 h` : c'est une décision assumée de fin de compétition que nous distinguons clairement de nos trois contributions validées en ablation.

### B. Aspects techniques, modèles & deep learning

**Q4. Un réseau de neurones profond sur seulement 35 stations ne sur-apprend-il pas les sites ?** *(→ Tiphain ou Antoine)*
> C'était précisément le risque signalé en cours. Nous l'avons contré de trois façons : (1) nous avons **exclu latitude et longitude** des entrées du réseau ; (2) nous entraînons le réseau sur les **3,36 millions d'heures** avec une perte hybride `L1(dh) + 4 × BCE(h)` qui régularise fortement ; (3) nous l'avons évalué uniquement sur des stations entièrement cachées (`+0,034 h` toutes années sur 6 climats sur 7). Son gain plus faible sur 2025 (`+0,017 h`) confirme toutefois qu'il reste un complément aux arbres, pas un remplacement.

**Q5. Comment garantissez-vous qu'il n'y a aucune fuite dans votre empilement à deux niveaux ?** *(→ Bastien ou Tiphain)*
> D'abord, `src/rules.py` bloque dès la lecture toute ligne de test ou des années 2024/2026 dans `fit()`. Ensuite, pour produire les variables du niveau 1 (modèle horaire v2 et réseau), nous effectuons un `GroupKFold` interne à 4 plis **par station** à l'intérieur de `fit()` : chaque station d'entraînement reçoit donc des prédictions horaires venant d'un modèle qui ne l'a jamais vue. Enfin, en prédiction (`predict`), la cible horaire `h` n'est jamais lue.

**Q6. Pourquoi garder latitude et longitude dans les arbres, mais pas dans le réseau de neurones ?** *(→ Tiphain ou Chloé)*
> Nous avons testé leur retrait en ablation *(Annexe 18)* : les retirer des arbres dégrade l'erreur de **`+0,034 h`** toutes années et **`+0,048 h`** sur 2025, car elles portent le gradient climatique nord/sud et océanique/continental. Dans le réseau profond, beaucoup plus flexible sur 48 heures continues, les masquer empêche la mémorisation des 35 sites tout en laissant les arbres de niveau 2 exploiter le gradient géographique.

**Q7. Comment avez-vous géré les bugs matériels / la reproductibilité technique ?** *(→ Bastien)*
> Sur le conteneur GPU T4 de l'école, XGBoost 3.x plantait lors de l'allocation mémoire CUDA (`cuMemCreate`). Nous avons écrit un module dédié (`src/gpu.py`) qui teste le GPU dans un sous-processus isolé et bascule proprement sur CPU en cas d'échec, sans interrompre `fit()`. Le dépôt embarque en plus environ 100 tests unitaires automatisés et des versions de paquets épinglées dans `requirements.txt`.

### C. Rapport coût / bénéfice & contraintes opérationnelles

**Q8. Quel est le rapport coût / bénéfice de vos modèles ? Lequel déploieriez-vous en production chez INRAE ?** *(→ Bastien ou Antoine)*
> Tout dépend de l'usage *(Annexe 17)* :
> - **Pour un déploiement opérationnel frugal**, nous recommandons **M6** (`2,574 h` au public) : il s'entraîne en **3 min 45 sur un simple CPU**, ne nécessite aucun GPU ni donnée externe, et capture déjà **89 % du gain total** depuis la baseline (`−0,74 h` sur `−0,88 h`).
> - **Pour la compétition**, **D3** va chercher les `−0,09 h` supplémentaires en **37 min sur GPU** (≈ **4 h sur CPU 4 cœurs**, sous la limite des 6 h). Les mélanges finaux ajoutent AS1 pour les derniers centièmes d'heure, avec une vigilance particulière sur le budget de 6 h si l'évaluation finale tourne sans GPU.

### D. Données, capteurs & règles du concours

**Q9. Pourquoi ne pas simplement supprimer les années 2015–2018 après avoir trouvé la rupture de 2018 ?** *(→ Chloé)*
> Nous l'avons testé *(Annexe 18)* : entraîner uniquement sur 2019–2025 dégrade l'erreur de **`+0,080 h` sur le pli 2023** (et `+0,262 h` en CV fixe sur M6), car on perd près de la moitié de l'historique météo, en particulier sur les climats rares (T1 montagne et T2 semi-continental n'ont qu'une station d'entraînement). Garder tout l'historique avec l'indicateur binaire `année ≥ 2018` permet d'apprendre la physique météo sur 10 ans tout en appliquant le niveau des nouveaux capteurs à 2024 et 2026.

**Q10. N'avez-vous pas sur-ajusté le classement public avec vos sondes d'hiver (`+0,83 h`) ?** *(→ Antoine ou Bastien)*
> C'est une limite que nous assumons clairement. D'abord, nous sommes restés strictement dans le cadre de l'exception orale accordée le 15 décembre : **un seul paramètre global** appliqué uniformément aux 14 stations (jamais station par station), codé en dur dans `predict()` sans toucher à `fit()`. Ensuite, nous avons simulé la transposition vers le classement privé : comme les stations privées partagent exactement les mêmes années (2024 et 2026) que les stations publiques, la part liée à la météo hivernale de ces deux années se transpose, mais pas la part liée aux 7 stations spécifiques (≈ 50 % du gain).

**Q11. Pourquoi le modèle fait-il encore ~2,4 h d'erreur ? Où est le plancher ?** *(→ Chloé ou Bastien)*
> Nos analyses d'erreur montrent que le modèle écrase les extrêmes : il surestime en moyenne de **`+1,8 h`** les jours secs (`dh = 0`) et sous-estime de **`5 à 7 h`** les jours saturés (`dh = 24 h`). Or les jours secs mal prédits présentent exactement les mêmes conditions météo que des jours mouillés sur d'autres stations : l'écart vient de la sensibilité propre à chaque capteur (exposition, encrassement, calibration). C'est un bruit irréductible pour une station jamais vue, cohérent avec le plancher de 2,0–2,5 h observé dans la littérature sur sites inédits.

### E. Organisation & usage de l'IA générative

**Q12. Comment avez-vous travaillé à 4 et encadré l'usage de l'IA générative ?** *(→ Chloé ou Antoine)*
> Nous avons structuré le dépôt en **4 branches et 4 rôles clairs** (orchestration, pipeline/validation, variables/modèles, recherche/critique), avec relecture croisée obligatoire de chaque pull request avant fusion sur `main`. Nous avons utilisé **Claude Code** et **Gemini (Antigravity)** en appui pour le code, les scripts d'ablation et la bibliographie, en journalisant chaque usage dans `ai_usage/`. Toutes les décisions scientifiques, revues de `git diff` et soumissions Kaggle sont restées 100 % humaines, et nous avons vérifié indépendamment les références (DOI Crossref), les schémas d'API (ce qui a permis d'exclure `DHUMEC`) et rejeté par validation croisée de nombreuses pistes proposées par l'IA.
