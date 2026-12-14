# Sujet : prédire la durée d'humectation foliaire

Source : sujet officiel « Predicting leaf wetness duration at INRAE weather stations over the period 2015-2026 », Hackathon 2026, 3A 2IA, IMT Mines Alès / INRAE.
Organisateurs et équipe pédagogique : Jules Leguy, Carina Furusho Percot (AgroClim, INRAE), Nicolas Sutton-Charani, Samy Castro, Hajer Fradi.

## 1. Contexte et objectif

La durée d'humectation foliaire est le nombre d'heures par jour pendant lesquelles les feuilles sont mouillées, que l'eau vienne de la pluie, de la rosée ou du brouillard. Certaines maladies des cultures ne se développent que si les feuilles restent mouillées assez longtemps. Elle est rarement mesurée : les capteurs sont délicats à entretenir et la plupart des stations, y compris celles de Météo-France, n'en ont pas.

L'unité AgroClim de l'INRAE a équipé une cinquantaine de stations de son réseau. Le but est d'apprendre à **estimer la durée d'humectation quotidienne à partir de variables météo standard** (température, humidité, pluie, vent, rayonnement) ou de sources externes, pour pouvoir l'appliquer à des stations sans capteur.

Le sujet laisse une grande latitude : données externes autorisées, prétraitements et modèles libres, dans le respect des règles. **L'originalité de l'approche est un critère d'évaluation.**

Experte du domaine : Carina Furusho Percot (AgroClim, INRAE), exposé le lundi matin.

## 2. Données

- Réseau de stations agroclimatiques INRAE AgroClim, licence Etalab 2.0.
- Pas de temps journalier et horaire. Public jusqu'à fin 2025 ; l'INRAE a fourni une extraction 2026 (non publique), utilisée pour le test.
- **53 stations** ayant mesuré l'humectation de 2015 à 2025 : 49 en métropole, 4 outre-mer (Guyane, Guadeloupe).
- Entrées : températures de l'air et du sol, humidité, précipitations, rayonnement, vent, plus l'identifiant, les coordonnées et l'altitude de chaque station.
- **Les données journalières ont été filtrées** par l'INRAE (principales valeurs aberrantes retirées), mais il peut en rester. **Les données horaires ne sont pas filtrées.**

## 3. Stations et années d'entraînement et de test

- **Années de test : 2024 et 2026.** Les autres sont des années d'entraînement.
- **39 stations d'entraînement** (dont les 4 d'outre-mer) et **14 stations de test**, deux par type climatique de métropole présent dans le réseau.
- On reçoit les données des stations d'entraînement pour les années d'entraînement ; pour les années de test, seules les entrées sont fournies, pour toutes les stations, sur Kaggle.
- La typologie climatique (Joly et al., 2010) ne couvre ni la Corse ni l'outre-mer.

| Type climatique | Stations de test (département) |
|---|---|
| 1 Montagne | Chaux-des-Prés (39), Laqueuille (63) |
| 2 Semi-continental | Bergheim (68), Mirecourt (88) |
| 3 Océanique dégradé | Le Pin-au-Haras (61), Mons-en-Chaussée (80) |
| 4 Océanique altéré | Le Rheu (35), Montreuil-Bellay (49) |
| 5 Océanique franc | Ploudaniel (29), Saint-Laurent-de-la-Prée (17) |
| 7 Bassin du Sud-Ouest | Auzeville-Tolosane (31), Prigonrieux (24) |
| 8 Méditerranéen franc | Avignon (84), Gruissan (11) |

## 4. Évaluation

- On prédit la durée d'humectation quotidienne, **en heures**, pour chaque station de test et chaque jour des années de test.
- Métrique : **MAE** entre durées prédites et mesurées, sur les 14 stations de test pendant les 2 années de test. Les scores ne portent que sur ces stations et ces années.
- Les 14 stations sont réparties en deux groupes de 7, chacun avec une station par type climatique :
  - score **public** (affiché pendant l'événement) sur un groupe ;
  - classement **final (privé)** sur l'autre groupe uniquement, révélé à la fin des soutenances.
  - Dans les deux scores, chaque type climatique pèse à peu près autant. La composition des groupes n'est pas communiquée.
- **3 soumissions par jour maximum, 6 le jeudi 17 décembre** (pour l'étude d'ablation). Les jours sont comptés en UTC : la limite se réinitialise à 1:00, heure de Paris.

## 5. Notation de l'équipe (sur 40)

- 20 points : rapport et soutenance, évalués ensemble (méthodologie et qualité de présentation).
- 10 points : classement final (privé).
- 10 points : originalité. Récompense les contributions absentes ou rares chez les autres équipes, à condition que le jury les juge pertinentes pour le problème.

---
Antoine CASSE
