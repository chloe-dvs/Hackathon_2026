"""Mesures de la version D1 (docs/recherche/pistes_sous_2h.md), à lancer sur le PC d'Antoine.

    python experiments/d1/mesures_d1.py <dossier train> <dossier test> <sample_submission.csv>

À lancer depuis la racine du dépôt (branche d1). Base = PE1.1 (use_rupture_continue=False),
meilleur score public au 15/12. Étapes, dans l'ordre, chacune reprise si son JSON existe déjà :
  A. CV fixe : D1 (avec écriture de soumissions_locales/D1.csv), H2, D1 sans réseau, D1 poids 1,0 ;
  B. plis 2025 et 2023 de D1, puis de la meilleure variante de A si ce n'est pas D1 ;
  C. CV fixe de D1 sans ensemble (ablation).
Références PE1.1 déjà mesurées sur ce PC (MAE moyenne par climat) : CV fixe 2,956 ; 2025 2,965 ;
2023 2,663. Sorties : experiments/d1/resultats/*.json et bilan.txt (hors dépôt tant que rien n'est
poussé). Un échec n'arrête pas les étapes suivantes.
Antoine CASSE
"""
import json
import subprocess
import sys
import time
from pathlib import Path

BASE = {"use_rupture_continue": False}
D1 = {**BASE, "use_horaire_v2": True, "use_ensemble": True, "use_reseau_horaire": True, "poids_anciens": 0.5}
CONFIGS = {
    "D1": D1,
    "H2": {**BASE, "use_horaire_v2": True, "use_ensemble": False, "use_reseau_horaire": False},
    "D1_sans_reseau": {**D1, "use_reseau_horaire": False},
    "D1_poids1": {**D1, "poids_anciens": 1.0},
    "D1_sans_ensemble": {**D1, "use_ensemble": False},
}
REF = {"fixe": 2.956, "2025": 2.965, "2023": 2.663}
SORTIE = Path("experiments/d1/resultats")


def journal(msg: str) -> None:
    ligne = f"{time.strftime('%H:%M:%S')} {msg}"
    print(ligne, flush=True)
    with open(SORTIE / "journal.txt", "a", encoding="utf-8") as f:
        f.write(ligne + "\n")


def lancer(nom: str, mesure: str, extra: list) -> dict | None:
    cible = SORTIE / f"{nom}_{mesure}.json"
    if cible.exists() and cible.stat().st_size > 0:
        journal(f"déjà fait : {cible.name}")
        return json.loads(cible.read_text(encoding="utf-8"))
    cmd = [sys.executable, "-m", "src.cv", "--train", TRAIN, "--params", json.dumps(CONFIGS[nom])] + extra
    journal(f"lance {nom} {mesure}")
    t0 = time.time()
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    texte = res.stdout or ""
    debut, fin = texte.find("{"), texte.rfind("}")
    if res.returncode != 0:
        # Sous Windows, Python peut planter en se fermant après un entraînement GPU du réseau :
        # un JSON complet déjà imprimé reste un résultat valable.
        (SORTIE / f"{nom}_{mesure}.erreur.txt").write_text((res.stderr or "")[-6000:], encoding="utf-8")
        try:
            complet = "mae_climate_mean" in json.loads(texte[debut:fin + 1])
        except ValueError:
            complet = False
        if not complet:
            journal(f"ÉCHEC {nom} {mesure} après {time.time() - t0:.0f} s (voir .erreur.txt)")
            return None
        journal(f"fin anormale ignorée {nom} {mesure} (code {res.returncode}, voir .erreur.txt)")
    cible.write_text(texte[debut:fin + 1], encoding="utf-8")
    (SORTIE / f"{nom}_{mesure}.stdout.txt").write_text(texte, encoding="utf-8")
    r = json.loads(texte[debut:fin + 1])
    journal(f"fini {nom} {mesure} en {time.time() - t0:.0f} s : climat {r.get('mae_climate_mean')} "
            f"(PE1.1 {REF[mesure]}), globale {r.get('mae'):.3f}")
    return r


def bilan(res: dict) -> None:
    lignes = ["Version D1 : MAE moyenne par climat (écart avec PE1.1)", ""]
    for (nom, mesure), r in sorted(res.items()):
        if r is None:
            lignes.append(f"{nom:18s} {mesure:5s} échec")
            continue
        c = r.get("mae_climate_mean")
        lignes.append(f"{nom:18s} {mesure:5s} {c:.3f} ({c - REF[mesure]:+.3f})  globale {r['mae']:.3f}  "
                      f"{r.get('secondes_cv', 0):.0f} s  par climat {r.get('mae_by_climate')}")
    (SORTIE / "bilan.txt").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print("\n".join(lignes), flush=True)


def main() -> None:
    global TRAIN
    if len(sys.argv) != 4:
        sys.exit("usage : python experiments/d1/mesures_d1.py <train> <test> <sample_submission.csv>")
    TRAIN, test, sample = sys.argv[1:]
    SORTIE.mkdir(parents=True, exist_ok=True)
    Path("soumissions_locales").mkdir(exist_ok=True)
    res = {}
    # A. CV fixe ; la première écrit aussi la soumission D1
    res[("D1", "fixe")] = lancer("D1", "fixe", ["--test", test, "--sample-submission", sample,
                                                "--out", "soumissions_locales/D1.csv"])
    for nom in ("H2", "D1_sans_reseau", "D1_poids1"):
        res[(nom, "fixe")] = lancer(nom, "fixe", [])
        bilan(res)
    # B. plis 2025 et 2023 de D1, puis de la meilleure variante si ce n'est pas D1
    faits = {k: v for k, v in res.items() if v is not None}
    meilleur = min(faits, key=lambda k: faits[k]["mae_climate_mean"])[0] if faits else "D1"
    for nom in dict.fromkeys(["D1", meilleur]):
        for annee in ("2025", "2023"):
            res[(nom, annee)] = lancer(nom, annee, ["--annees-val", annee])
            bilan(res)
    if meilleur != "D1":
        res[(meilleur, "fixe_soumission")] = None
        lancer_soumission = [sys.executable, "-m", "src.cv", "--train", TRAIN, "--params",
                             json.dumps(CONFIGS[meilleur]), "--n-splits", "2", "--test", test,
                             "--sample-submission", sample, "--out", f"soumissions_locales/{meilleur}.csv"]
        journal(f"soumission locale de {meilleur}")
        subprocess.run(lancer_soumission, capture_output=True, text=True, encoding="utf-8")
        del res[(meilleur, "fixe_soumission")]
    # C. ablation de l'ensemble
    res[("D1_sans_ensemble", "fixe")] = lancer("D1_sans_ensemble", "fixe", [])
    bilan(res)
    journal("terminé")


if __name__ == "__main__":
    main()
