# Référence horaire des données horaires Kaggle

Généré par `experiments/exploration/fuseaux_horaires.py` sur `train` (39 stations).

- **Métropole : heures en UTC.** Le centre du rayonnement tombe sur le midi solaire UTC (à ±0,3 h), sans différence été / hiver : pas d'heure de Paris, pas de changement d'heure.
- **Guadeloupe (971) : heure locale UTC−4 ; Guyane (973) : heure locale UTC−3.** Le centre du rayonnement est vers 12 h alors que le midi solaire UTC est vers 16 h et 15,5 h.
- **`heure` = fin d'intervalle (1 à 24)** et la journée de `daily` est la somme des heures 1 à 24 de la même `date_j`, à toutes les stations (meilleur recalage = 0 h).
- **Conséquences.** Les heures de chaque station restent proches de l'heure solaire locale (moins de 40 min d'écart) : les variables horaires sont comparables entre stations. Pour joindre une source en UTC (ERA5) : aucun décalage en métropole ; outre-mer, heure UTC = heure locale + 4 h (Guadeloupe) ou + 3 h (Guyane), donc le jour local va de 04 h à 04 h UTC (03 h à 03 h en Guyane). Les 14 stations de test sont toutes en métropole.

| station | nom | longitude | midi solaire UTC | centre rg hiver | centre rg été | décalage hiver (h) | décalage été (h) | meilleur recalage daily/hourly (h) | MAE dh vs somme h |
|---|---|---|---|---|---|---|---|---|---|
| 12232002 | SAINT-JEAN-ET-SAINT-PAUL | 3.1 | 11.79 | 11.94 | 11.9 | 0.1 | 0.1 | 0 | 0.003 |
| 13103002 | SALON-DE-PROVENCE | 4.99 | 11.67 | 11.81 | 11.72 | 0.1 | 0.1 | 0 | 0.004 |
| 20303002 | SAN-GIULIANO | 9.53 | 11.36 | 11.39 | 11.32 | 0.0 | -0.0 | 0 | 0.015 |
| 21106002 | BRETENIÈRE | 5.1 | 11.66 | 11.81 | 11.7 | 0.2 | 0.0 | 0 | 0.001 |
| 26313003 | SAINT-MARCEL-LÈS-VALENCE | 4.93 | 11.67 | 11.84 | 11.68 | 0.2 | 0.0 | 0 | 0.003 |
| 29170002 | PLOMELIN | -4.13 | 12.28 | 12.35 | 12.38 | 0.1 | 0.1 | 0 | 0.01 |
| 30034004 | BELLEGARDE | 4.46 | 11.7 | 11.85 | 11.72 | 0.1 | 0.0 | 0 | 0.004 |
| 30117002 | FOURQUES | 4.56 | 11.7 | 11.82 | 11.72 | 0.1 | 0.0 | 0 | 0.012 |
| 30258005 | SAINT-GILLES | 4.41 | 11.71 | 11.81 | 11.73 | 0.1 | 0.0 | 0 | 0.005 |
| 33080002 | CADAUJAC | -0.56 | 12.04 | 12.18 | 12.18 | 0.1 | 0.1 | 0 | 0.005 |
| 33122004 | CESTAS | -0.78 | 12.05 | 12.12 | 12.17 | 0.1 | 0.1 | 0 | 0.005 |
| 33533002 | TOULENNE | -0.28 | 12.02 | 12.18 | 12.16 | 0.2 | 0.1 | 0 | 0.003 |
| 33550003 | VILLENAVE-D'ORNON | -0.58 | 12.04 | 12.23 | 12.16 | 0.2 | 0.1 | 0 | 0.004 |
| 34150002 | MARSEILLAN PLAGE | 3.57 | 11.76 | 11.92 | 11.75 | 0.2 | -0.0 | 0 | 0.006 |
| 34154004 | MAUGUIO | 3.98 | 11.73 | 11.88 | 11.78 | 0.1 | 0.0 | 0 | 0.006 |
| 34172005 | MONTPELLIER | 3.87 | 11.74 | 11.87 | 11.76 | 0.1 | 0.0 | 0 | 0.006 |
| 34237001 | ROUJAN | 3.32 | 11.78 | 11.89 | 11.79 | 0.1 | 0.0 | 0 | 0.012 |
| 34337004 | VILLENEUVE-LÈS-MAGUELONE | 3.85 | 11.74 | 11.88 | 11.75 | 0.1 | 0.0 | 0 | 0.004 |
| 40272002 | SAINT-MARTIN-DE-HINX | -1.3 | 12.09 | 12.36 | 12.37 | 0.3 | 0.3 | 0 | 0.009 |
| 44026001 | CARQUEFOU | -1.46 | 12.1 | 12.21 | 12.21 | 0.1 | 0.1 | 0 | 0.011 |
| 45234009 | ORLÉANS | 1.91 | 11.87 | 12.02 | 11.96 | 0.1 | 0.1 | 0 | 0.005 |
| 46084002 | CREYSSE | 1.61 | 11.89 | 12.07 | 12.04 | 0.2 | 0.1 | 0 | 0.004 |
| 47038002 | BOURRAN | 0.41 | 11.97 | 12.11 | 12.08 | 0.1 | 0.1 | 0 | 0.012 |
| 49249001 | LA POUËZE | -0.83 | 12.06 | 12.14 | 12.12 | 0.1 | 0.1 | 0 | 0.005 |
| 51242002 | FAGNIÈRES | 4.31 | 11.71 | 11.83 | 11.79 | 0.1 | 0.1 | 0 | 0.011 |
| 54113002 | CHAMPENOUX | 6.34 | 11.58 | 11.69 | 11.61 | 0.1 | 0.0 | 0 | 0.006 |
| 56144001 | NAIZIN | -2.82 | 12.19 | 12.32 | 12.26 | 0.1 | 0.1 | 0 | 0.01 |
| 63113002 | CLERMONT-FERRAND | 3.14 | 11.79 | 11.88 | 11.72 | 0.1 | -0.1 | 0 | 0.009 |
| 63345002 | SAINT-GÈNES-CHAMPANELLE | 3.02 | 11.8 | 11.86 | 11.82 | 0.1 | 0.0 | 0 | 0.011 |
| 66002002 | ALÉNYA | 2.97 | 11.8 | 11.93 | 11.71 | 0.1 | -0.1 | 0 | 0.007 |
| 68066002 | COLMAR | 7.33 | 11.51 | 11.63 | 11.5 | 0.1 | -0.0 | 0 | 0.002 |
| 78615002 | THIVERVAL-GRIGNON | 1.95 | 11.87 | 11.95 | 11.9 | 0.1 | 0.0 | 0 | 0.005 |
| 78646005 | VERSAILLES | 2.09 | 11.86 | 11.98 | 11.89 | 0.1 | 0.0 | 0 | 0.007 |
| 86139002 | LUSIGNAN | 0.12 | 11.99 | 12.07 | 12.09 | 0.1 | 0.1 | 0 | 0.013 |
| 91272001 | GIF-SUR-YVETTE | 2.15 | 11.86 | 11.96 | 11.98 | 0.1 | 0.1 | 0 | 0.01 |
| 97015001 | SINNAMARY | -52.9 | 15.53 | 12.66 | 12.75 | -2.9 | -2.8 | 0 | 0.014 |
| 97117001 | LE MOULE | -61.32 | 16.09 | 12.14 | 12.01 | -3.9 | -4.1 | 0 | 0.003 |
| 97118002 | PETIT-BOURG | -61.66 | 16.11 | 12.14 | 12.1 | -4.0 | -4.0 | 0 | 0.029 |
| 97119001 | PETIT-CANAL | -61.49 | 16.1 | 12.2 | 12.11 | -3.9 | -4.0 | 0 | 0.692 |
