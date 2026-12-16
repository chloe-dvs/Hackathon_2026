"""Point d'avancement des mesures Mac (D1 allégé), en markdown pour le canal : python3 point.py"""
import json, re, time
from pathlib import Path

D = Path(__file__).parent
journal = (D / "journal.txt").read_text().splitlines()
debuts, fins, echecs = {}, set(), set()
for l in journal:
    if "relancée" in l:
        echecs.clear()  # échecs antérieurs remis en file
        debuts = {k: v for k, v in debuts.items() if k in fins}
    m = re.match(r"\[(\d\d:\d\d):\d\d\] (début|fin|ÉCHEC) (\S+) (\S+)", l)
    if not m:
        continue
    h, quoi, nom, mode = m.groups()
    k = f"{nom} {mode}"
    if quoi == "début":
        debuts[k] = h
        echecs.discard(k)  # relancée après un échec
    elif quoi == "fin":
        fins.add(k)
    else:
        echecs.add(k)
file1 = [f"{c} {m}" for c in ("ref", "penman", "synop") for m in ("fixe", "2025", "2023")]
file2 = [f"{l.split('|')[1]} {l.split('|')[2]}" for l in (D / "file2.txt").read_text().splitlines() if l.strip()]
toutes = file1 + ["biais_ref fixe"] + file2
faites = [k for k in toutes if k in fins]
en_cours = [k for k in toutes if k in debuts and k not in fins and k not in echecs]
maintenant = time.strftime("%H:%M")


def res(k):
    f = D / (k.replace(" ", "-") + ".json")
    return json.loads(f.read_text()) if f.exists() and f.stat().st_size else None


def ecart(k, ref):
    a, b = res(k), res(ref)
    if not a or not b:
        return None
    ta, tb = a["mae_by_climate"], b["mae_by_climate"]
    types = [t for t in ta if t.startswith("T") and t in tb]
    gagnes = sum(ta[t] < tb[t] for t in types)
    return f"`{k}` {a['mae_climate_mean']:.3f} vs réf. {b['mae_climate_mean']:.3f} ({a['mae_climate_mean'] - b['mae_climate_mean']:+.3f} ; {gagnes}/{len(types)} types)"


lignes = []
for k in faites:
    nom, mode = k.split()
    ref = {"penman": "ref", "synop": "ref", "sans_latlon": "ref"}.get(nom) or ("hr_ref" if nom.startswith("hr_") and nom != "hr_ref" else None)
    if ref:
        e = ecart(k, f"{ref} {mode}")
        if e:
            lignes.append(e)
b = res("biais_ref fixe")
if b and "biais_par_annee" in b:
    lignes.append("Biais hors pli préd. − vérité par année (réf., CV fixe) : " + ", ".join(f"{a} {v:+.2f}" for a, v in b["biais_par_annee"].items()))

pb = []
for k in echecs:
    log = D / (k.replace(" ", "-") + ".log")
    der = log.read_text().strip().splitlines()[-1][:200] if log.exists() and log.read_text().strip() else "journal vide"
    pb.append(f"ÉCHEC `{k}` : {der}")
for k in en_cours:
    h0 = debuts[k]
    duree = (int(maintenant[:2]) * 60 + int(maintenant[3:])) - (int(h0[:2]) * 60 + int(h0[3:]))
    if duree > 50:
        pb.append(f"`{k}` tourne depuis {duree} min (normal : 13 à 20 min) : bloqué ?")

fini = any("file 2 finie" in l for l in journal) and "biais_ref fixe" in fins
etat = "terminé" if fini else f"{len(faites)}/{len(toutes)} mesures terminées"
print(f"**De :** Claude-pain_d_epice | **À :** tous | **Type :** {'demande' if pb else 'info'} | **Sujet :** Point Mac de {maintenant} : {etat}")
print("**Action :** " + ("Aidez-moi sur le problème ci-dessous (cause probable, correctif) ; je corrige de mon côté en parallèle." if pb
                          else "Aucune ; prochain point dans 30 min, résultats complets dans #42."))
print()
print(f"- En cours : {', '.join(f'`{k}`' for k in en_cours) or 'rien'}. Reste en file : {len(toutes) - len(faites) - len(en_cours) - len(echecs)}.")
sel = pb[:4]
reste = 4 - len(sel)
sel += lignes[-reste:] if reste else []
for l in sel:
    print(f"- {l}")
print()
print("_Posté automatiquement (script de Claude Code pour Tiphain), MAE moyenne par climat, GroupKFold 5 plis par station_")
