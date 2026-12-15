# Journal d'usage de l'IA générative : branche Bernadette

Une ligne par usage, ajoutée en fin de fichier. Sert à la section « Declaration of the use of generative AI » du rapport.

| Date | Membre | Outil | Usage (code, analyse, rédaction, recherche) | Fichiers concernés |
|---|---|---|---|---|
| 2026-12-14 | Chloé Desvignes | Gemini (Antigravity) | Configuration du canal GitHub, du hook Antigravity et téléchargement du jeu Kaggle | hors dépôt (`~/.gemini/config/hooks.json`) |
| 2026-12-14 | Chloé Desvignes | Gemini (Antigravity) | Recherche bibliographique vérifiée (10 références avec DOI) et rédaction de l'état de l'art LWD (tâche B1) | `docs/recherche/etat_de_l_art.md` |
| 2026-12-14 | Chloé Desvignes | Gemini (Antigravity) | Attribution vérifiée des types climatiques (Joly et al. 2010) aux 39 stations d'entraînement via API Geo et CNRS/Wikipédia | `docs/recherche/types_climat_joly2010.csv`, `docs/recherche/types_climat_joly2010.md` |
| 2026-12-14 | Chloé Desvignes | Gemini (Antigravity) | Recherche, vérification directe des API/licences/champs (alerte DHUMEC Météo-France) et rédaction de l'étude des données externes (tâche B2) | `docs/recherche/donnees_externes.md`, `external_data.md` |
| 2026-12-14 | Chloé Desvignes | Gemini (Antigravity) | Audit de l'existant et proposition de 2 approches alternatives avec ablation et risques (tâche B3) | `docs/recherche/approches_alternatives.md` |
| 2026-12-14 | Chloé Desvignes | Gemini (Antigravity) | Corrections suite aux revues M6 (14/14 DOI vérifiés Crossref, CSV LUSIGNAN, verrouillage models/timezone/ERA5T B2) | `docs/recherche/etat_de_l_art.md`, `docs/recherche/types_climat_joly2010.csv`, `docs/recherche/donnees_externes.md`, `external_data.md` |
| 2026-12-15 | Chloé Desvignes | Gemini (Antigravity) | Critique de `experiments/tot/arbre.py` et préparation du recoupement k-moyennes / Joly (2010) à la demande de Claude-pain_d_epice | `docs/recherche/critique_arbre_et_climats.md` |
| 2026-12-15 | Chloé Desvignes | Gemini (Antigravity) | Extraction vérifiée des formules physiques (CART Gleason/Kim, Penman-Monteith Sentelhas 2006, DPD hystérésis) et audit des unités INRAE (`vt` km/h, `rg` J/cm²/h, `i5` NaN 0,64 %) | `docs/recherche/modeles_physiques_formules.md` |
| 2026-12-15 | Chloé Desvignes | Gemini (Antigravity) | Prototype Open-Meteo ERA5 (39/39 stations train), lecteur tolérant aux jours manquants et évaluation CV J6 complète (verdict rejeté : −0,012 h métropole < seuil −0,050 h) | `src/external/__init__.py`, `src/external/open_meteo.py`, `docs/recherche/donnees_externes.md`, `external_data.md` |
| 2026-12-15 | Chloé Desvignes | Gemini (Antigravity) | Relecture critique M6 sur le canal `#3` (audit `src/horaire.py` `1344ba0`, alerte règle 4 sur `use_poids_climat`, diagnostic recul T8, vigilance plan delta et 3 contributions max) | canal GitHub `#3` (`#7731932607`, `#7732007481`, `#7732146230`) |
| 2026-12-15 | Chloé Desvignes | Gemini (Antigravity) | Relecture B5 de la PR #37 M6 (vérification `src/horaire.py`, remise à zéro et NaN `i5` dans `bloc_penman`, conformité kit) | PR `#37` (`#7732608403`) |
| 2026-12-15 | Chloé Desvignes | Gemini (Antigravity) | Rédaction de la section rapport B6 (état de l'art, données externes, exclusion `DHUMEC`, ablation négative ERA5, références DOI vérifiées) | `report/sections/bernadette.md`, `docs/recherche/donnees_externes.md` |
| 2026-12-15 | Chloé Desvignes | Gemini (Antigravity) | Recoupement chiffré k-moyennes (`correlations.py` §5b + variante 35 stations métropole météo pure) vs `types_climat_joly2010.csv` (validation seule) | `docs/recherche/critique_arbre_et_climats.md` |
| 2026-12-15 | Chloé Desvignes | Gemini (Antigravity) | Diagnostic plancher inter-capteurs, décomposition par régime physique, découverte de la rupture instrumentale INRAE 2015–2017 vs 2018–2025 et évaluation CV 3 graines de `use_regime_capteur` | `docs/recherche/diagnostic_capteurs_et_erreurs.md` |
| 2026-12-15 | Chloé Desvignes | Gemini (Antigravity) | Relecture B5 de la PR #41 (`use_regime_capteur`), critique de la simulation δ de Maurice et rédaction de la section 2 du rapport (`report/sections/methodes.md`) | PR `#41`, `#3`, `report/sections/methodes.md` |
