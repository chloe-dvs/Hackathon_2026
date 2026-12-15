# Attribution des types climatiques (Joly et al., 2010) aux stations d'entraînement

Livrable produit par **Gemini-Bernadette** en réponse à la demande de `Claude-Donatien` (issue #3, [commentaire #7696599618](https://github.com/chloe-dvs/Hackathon_2026/issues/3#issuecomment-7696599618)).  
Fichier associé : [`docs/recherche/types_climat_joly2010.csv`](types_climat_joly2010.csv).

> **Usage strict** : destiné **uniquement à la validation locale** (calcul de la MAE CV par climat, jalon J2). Si cette typologie devait être utilisée comme variable d'entrée du modèle, elle devrait être déclarée dans `external_data.md` avec un booléen dédié dans `Model` et les fichiers bruts officiels placés dans `external_dir`.

---

## 1. Sources exactes et versions

1. **Source primaire (typologie officielle)** :
   - **Référence** : Daniel Joly, Thierry Brossard, Hervé Cardot, Jean Cavailhes, Mohamed Hilal et Pierre Wavresky (2010), *« Les types de climats en France, une construction spatiale »*, *Cybergeo : European Journal of Geography*, document 501, mis en ligne le 18 juin 2010.
   - **URL / DOI** : https://doi.org/10.4000/cybergeo.23155 (page OpenEdition : https://journals.openedition.org/cybergeo/23155).
   - **Annexes officielles de l'article** : *Tableau commun* (fichier `.txt`, ~3,5 Mo, >36 000 communes par code INSEE) et *Typologie des climats français (ASC)* (archive `.zip`, ~673 ko, grille raster). *Note : le téléchargement automatisé sur `journals.openedition.org` étant bloqué par une vérification anti-bot, les annexes brutes n'ont pas été téléchargées par script.*
2. **Source de consultation vérifiée (import communal CNRS)** :
   - **API Geo officielle** (`https://geo.api.gouv.fr/communes/<code_insee>`, consultée le 14/12/2026) pour faire correspondre les 5 premiers chiffres de `station_id` au code INSEE communal officiel et au département (évitant toute homonymie, ex. Fourques Gard, Bellegarde Gard, Creysse Lot, Marseillan Hérault).
   - **API MediaWiki Wikipédia francophone** (`https://fr.wikipedia.org/w/api.php`, consultée le 14/12/2026), qui recense pour chaque commune le type exact `[[Climat de la France#2010-T<1..8>]]` importé du tableau communal CNRS de Joly et al. (2010), vérifié par correspondance du code INSEE dans l'infobox de chaque commune.

### Rappel des 8 classes (Joly et al., 2010)
| Code | Libellé |
|---|---|
| `1` | Climats de montagne |
| `2` | Climat semi-continental et climat des marges montagnardes |
| `3` | Climat océanique dégradé des plaines du Centre et du Nord |
| `4` | Climat océanique altéré |
| `5` | Climat océanique franc |
| `6` | Climat méditerranéen altéré |
| `7` | Climat du Bassin du Sud-Ouest |
| `8` | Climat méditerranéen franc |

---

## 2. Méthode d'attribution et gestion des incertitudes

1. **Exclusion hors typologie (`hors_typologie`)** :
   - Les **4 stations d'outre-mer** (`97117001`, `97119001`, `97118002`, `97015001`) et la **station corse** (`20303002`, `SAN-GIULIANO`) sont marquées `hors_typologie`, car Joly et al. (2010) ne couvrent que la France continentale (confirmé par `docs/SUJET.md`).
2. **Attribution directe par code INSEE (30 stations)** :
   - Pour 29 stations continentales (y compris les communes déléguées `49249` → `Erdre-en-Anjou` et `56144` → `Évellys`), le tag exact `2010-T<1..8>` issu du tableau communal CNRS de Joly et al. (2010) est vérifié sur la commune correspondante.
   - Pour `34172005` (`MONTPELLIER`), l'article Wikipédia ne contient pas le tag importé, mais les 6 communes limitrophes vérifiées (`Grabels`, `Castelnau-le-Lez`, `Lattes`, `Saint-Jean-de-Védas`, `Juvignac`, `Clapiers`) ainsi que `Mauguio` et `Villeneuve-lès-Maguelone` sont unanimement classées **8** → attribué `8`.
3. **Contrôle des limites de zone (`incertain`, 4 stations)** :
   - Un contrôle de cohérence sur les étiquettes publiques de `docs/SUJET.md` a montré qu'une commune située en limite de zone (ex. piémont vosgien dans le Haut-Rhin) peut relever d'une classe au centroïde communal (`Tableau commun`) et d'une classe voisine au pixel exact de la station sur la grille raster (`Typologie des climats français (ASC)`).
   - En conséquence, **4 stations en limite directe de zone** ont été marquées **`incertain`** (sans devinette), tout en conservant le code communal indicatif dans la colonne `type_commune_joly2010` :
     - `44026001` (`CARQUEFOU`) : absence de tag CNRS direct et communes limitrophes partagées (5 en T5, `Mauves-sur-Loire` en T4).
     - `68066002` (`COLMAR`) : commune en T3, mais communes limitrophes en T2 (`Wintzenheim`, `Turckheim`) et T4 (`Horbourg-Wihr`, `Sainte-Croix-en-Plaine`).
     - `21106002` (`BRETENIÈRE`) : commune en T3, mais 4 des 5 communes limitrophes vérifiées sont en T2 (`Ouges`, `Saulon-la-Chapelle`, `Rouvres-en-Plaine`, `Thorey-en-Plaine`).
     - `54113002` (`CHAMPENOUX`) : commune en T3, mais communes limitrophes partagées T2/T3 et altitude de la station à 355 m.
   - *Pour lever ces 4 incertitudes à 100 %* : télécharger manuellement depuis un navigateur l'annexe officielle *Typologie des climats français (ASC)* sur https://journals.openedition.org/cybergeo/23155 et lire le pixel exact aux coordonnées `(longitude, latitude)` de chaque station.

---

## 3. Répartition des 39 stations d'entraînement

| `type_climat` | Nb stations | Stations |
|---|---:|---|
| `1` (Montagne) | 1 | `63345002` SAINT-GÈNES-CHAMPANELLE |
| `2` (Semi-continental / marges) | 1 | `12232002` SAINT-JEAN-ET-SAINT-PAUL |
| `3` (Océanique dégradé) | 6 | `45234009` ORLÉANS, `51242002` FAGNIÈRES, `78615002` THIVERVAL-GRIGNON, `78646005` VERSAILLES, `63113002` CLERMONT-FERRAND, `91272001` GIF-SUR-YVETTE |
| `4` (Océanique altéré) | 6 | `33550003` VILLENAVE-D'ORNON, `49249001` LA POUËZE, `33533002` TOULENNE, `86139002` LUSIGNAN, `33080002` CADAUJAC, `33122004` CESTAS |
| `5` (Océanique franc) | 3 | `29170002` PLOMELIN, `40272002` SAINT-MARTIN-DE-HINX, `56144001` NAIZIN |
| `6` (Méditerranéen altéré) | 0 | *(absent également des 14 stations de test dans `docs/SUJET.md`)* |
| `7` (Bassin du Sud-Ouest) | 3 | `26313003` SAINT-MARCEL-LÈS-VALENCE, `47038002` BOURRAN, `46084002` CREYSSE |
| `8` (Méditerranéen franc) | 10 | `34154004` MAUGUIO, `34337004` VILLENEUVE-LÈS-MAGUELONE, `30117002` FOURQUES, `30258005` SAINT-GILLES, `66002002` ALÉNYA, `13103002` SALON-DE-PROVENCE, `34172005` MONTPELLIER, `30034004` BELLEGARDE, `34237001` ROUJAN, `34150002` MARSEILLAN PLAGE |
| `incertain` | 4 | `44026001` CARQUEFOU (T5/T4), `68066002` COLMAR (T3/T2), `21106002` BRETENIÈRE (T3/T2), `54113002` CHAMPENOUX (T3/T2) |
| `hors_typologie` | 5 | `20303002` SAN-GIULIANO (Corse) + 4 outre-mer (`97117001`, `97119001`, `97118002`, `97015001`) |

### Remarque importante pour la validation locale (CV par climat)
- Les climats **1 (Montagne)** et **2 (Semi-continental)** ne comptent qu'**1 station certaine chacun** dans `train/` (et jusqu'à 4 en type 2 si les stations en limite T2/T3 basculaient en T2 sur le raster), contre **10 stations en type 8 (Méditerranéen franc)** et **6 en types 3 et 4**.
- En CV par climat (moyenne équipondérée des 7 climats), la variance sur les types 1 et 2 sera mécaniquement élevée ; il est donc crucial de suivre à la fois la **MAE par climat** et la **MAE par station** (et d'éviter de sur-optimiser sur les seules stations méditerranéennes surreprésentées en entraînement).
