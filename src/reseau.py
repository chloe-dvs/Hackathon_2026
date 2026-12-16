"""Réseau séquentiel horaire (D1, booléen `use_reseau_horaire` de Model), empilé comme variable.

Pour chaque station et chaque jour J, le réseau lit une fenêtre de 48 heures (veille et jour J) de
mesures horaires standard et prédit, pour chacune des 24 heures de J, la probabilité que la feuille
soit mouillée. La somme des 24 probabilités estime dh. Architecture : deux convolutions 1D (champ
de quelques heures) puis un GRU bidirectionnel (dynamique sur 48 h), une sortie par heure.
Perte : écart absolu entre la somme prédite et dh (la métrique), plus l'entropie croisée horaire
sur h (supervision auxiliaire, entraînement seulement).

Comme la famille horaire (src/horaire.py) : les variables des jours d'entraînement du modèle
journalier viennent de prédictions hors pli (GroupKFold par station) ; le réseau final, appris sur
tous les jours d'entraînement, ne sert qu'aux jours à prédire. Normalisation apprise dans fit.
Latitude et longitude ne sont pas données au réseau (éviter de mémoriser les stations).
Demande `torch` ; GPU utilisé s'il passe l'essai de src/gpu.py (docs/recherche/pistes_sous_2h.md,
piste 2).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from .data import HOURLY_TARGET, TARGET
from .horaire import CLES, _point_de_rosee
from .horaire_v2 import elevation_solaire
from .features.regime import regime_part_reseau, regime_post2018

COLONNES_JOUR = ["nn_somme", "nn_n05"]
CANAUX_BASE = ["t", "u", "rr", "rg", "vt", "vx", "i5", "dep", "i5_td", "soleil", "h_sin", "h_cos",
               "doy_sin", "doy_cos", "altitude"]
CANAUX = CANAUX_BASE + ["regime_post2018", "regime_part_reseau"]
HP = dict(epoques=8, lot=512, lr=2e-3, decroissance=1e-4, largeur=64, poids_bce=4.0)


def canaux_actifs(regime: bool = False, rupture_continue: bool = False) -> list[str]:
    """Liste ordonnée des canaux horaires actifs selon les booléens de régime."""
    cols = list(CANAUX_BASE)
    if regime:
        cols.append("regime_post2018")
    if rupture_continue:
        cols.append("regime_part_reseau")
    return cols


def _canaux_horaires(hourly: pd.DataFrame, meta: pd.DataFrame,
                     regime: bool = False, rupture_continue: bool = False) -> pd.DataFrame:
    h = hourly.merge(meta, on="station_id", how="left")
    x = pd.DataFrame(index=h.index)
    for v in ("t", "u", "rr", "rg", "vt", "vx", "i5"):
        x[v] = pd.to_numeric(h[v], errors="coerce").astype("float32") if v in h else np.float32("nan")
    x["rr"] = np.log1p(x["rr"].clip(lower=0))
    td = _point_de_rosee(x["t"], x["u"])
    x["dep"] = (x["t"] - td).astype("float32")
    x["i5_td"] = (x["i5"] - td).astype("float32")
    lat = pd.to_numeric(h.get("latitude", pd.Series(np.nan, index=h.index)), errors="coerce").to_numpy()
    lon = pd.to_numeric(h.get("longitude", pd.Series(np.nan, index=h.index)), errors="coerce").to_numpy()
    x["soleil"] = elevation_solaire(lat, lon, h["datetime"])
    heure = h["datetime"].dt.hour
    x["h_sin"], x["h_cos"] = np.sin(2 * np.pi * heure / 24), np.cos(2 * np.pi * heure / 24)
    doy = h["date"].dt.day_of_year
    x["doy_sin"], x["doy_cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    x["altitude"] = pd.to_numeric(h.get("altitude", np.nan), errors="coerce")
    if regime:
        x["regime_post2018"] = regime_post2018(h["date"]).to_numpy()
    if rupture_continue:
        x["regime_part_reseau"] = regime_part_reseau(h["date"]).to_numpy()
    return x[canaux_actifs(regime, rupture_continue)].astype("float32")


def fenetres(hourly: pd.DataFrame, jours: pd.DataFrame,
             regime: bool = False, rupture_continue: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Tableaux (n_jours, 48, C) des canaux et (n_jours, 24) de h, dans l'ordre des lignes de `jours`.

    Une heure absente vaut NaN (la normalisation la met à 0 et un canal masque la signale).
    """
    meta_cols = [c for c in ("altitude", "latitude", "longitude") if c in jours.columns]
    meta = jours[["station_id"] + meta_cols].drop_duplicates("station_id")
    cles = jours[CLES].reset_index(drop=True)
    veilles = cles.assign(date=cles["date"] - pd.Timedelta(days=1))
    tous = pd.concat([cles, veilles]).drop_duplicates().reset_index(drop=True)
    index_jour = pd.MultiIndex.from_frame(tous)
    h = hourly.merge(tous, on=CLES, how="inner").reset_index(drop=True)
    n, C = len(tous), len(canaux_actifs(regime, rupture_continue))
    A = np.full((n, 24, C), np.nan, dtype="float32")
    H = np.full((n, 24), np.nan, dtype="float32")
    if len(h):
        lig = index_jour.get_indexer(pd.MultiIndex.from_frame(h[CLES]))
        creneau = ((h["datetime"] - h["date"]) / pd.Timedelta(hours=1)).round().astype(int).to_numpy() - 1
        ok = (lig >= 0) & (creneau >= 0) & (creneau < 24)
        A[lig[ok], creneau[ok]] = _canaux_horaires(h, meta, regime, rupture_continue).to_numpy()[ok]
        if HOURLY_TARGET in h:
            H[lig[ok], creneau[ok]] = pd.to_numeric(h[HOURLY_TARGET], errors="coerce").to_numpy()[ok]
    i_cur = index_jour.get_indexer(pd.MultiIndex.from_frame(cles))
    i_prev = index_jour.get_indexer(pd.MultiIndex.from_frame(veilles))
    X = np.concatenate([A[i_prev], A[i_cur]], axis=1)
    return X, H[i_cur]


def _torch():
    try:
        import torch
    except ImportError as e:
        raise ImportError("use_reseau_horaire=True demande le paquet torch") from e
    return torch


def _module(torch, C: int, largeur: int):
    nn = torch.nn

    class Reseau(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv = nn.Sequential(
                nn.Conv1d(C, largeur, 5, padding=2), nn.GELU(),
                nn.Conv1d(largeur, largeur, 5, padding=4, dilation=2), nn.GELU())
            self.gru = nn.GRU(largeur, largeur, num_layers=2, batch_first=True, bidirectional=True,
                              dropout=0.1)
            self.tete = nn.Linear(2 * largeur, 1)

        def forward(self, x):                       # x : (lot, 48, C)
            z = self.conv(x.transpose(1, 2)).transpose(1, 2)
            z, _ = self.gru(z)
            return self.tete(z[:, 24:, :]).squeeze(-1)   # logits des 24 heures du jour J

    return Reseau()


class ReseauHoraire:
    def __init__(self, random_state: int = 0, n_plis: int = 4, regime: bool = False,
                 rupture_continue: bool = False, hp: dict | None = None):
        self.random_state = random_state
        self.n_plis = n_plis
        self.regime = regime
        self.rupture_continue = rupture_continue
        self.hp = {**HP, **(hp or {})}

    # Normalisation (apprise dans fit) et canal masque
    def _normaliser(self, X: np.ndarray) -> np.ndarray:
        manque = np.isnan(X).any(axis=2, keepdims=True).astype("float32")
        Z = (X - self.moy_) / self.ect_
        Z = np.nan_to_num(Z, nan=0.0, posinf=0.0, neginf=0.0).clip(-6, 6)
        return np.concatenate([Z, manque], axis=2).astype("float32")

    def _entrainer(self, Z: np.ndarray, dh: np.ndarray, H: np.ndarray):
        """Entraîne sur self.device_ ; une erreur CUDA en cours de route fait reprendre sur CPU."""
        try:
            return self._entrainer_sur(Z, dh, H, self.device_)
        except Exception as e:   # erreurs CUDA de torch (noyau absent, mémoire, pilote)
            if self.device_ == "cpu":
                raise
            from .gpu import passer_au_cpu
            passer_au_cpu("torch", e)
            self.device_ = "cpu"
            return self._entrainer_sur(Z, dh, H, "cpu")

    def _entrainer_sur(self, Z: np.ndarray, dh: np.ndarray, H: np.ndarray, dev: str):
        torch = _torch()
        torch.manual_seed(self.random_state)
        rng = np.random.default_rng(self.random_state)
        net = _module(torch, Z.shape[2], self.hp["largeur"]).to(dev)
        opt = torch.optim.AdamW(net.parameters(), lr=self.hp["lr"], weight_decay=self.hp["decroissance"])
        n, lot = len(Z), self.hp["lot"]
        pas_total = max(1, self.hp["epoques"] * int(np.ceil(n / lot)))
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=self.hp["lr"], total_steps=pas_total)
        Zt, dht = torch.from_numpy(Z), torch.from_numpy(dh.astype("float32"))
        Ht = torch.from_numpy(np.nan_to_num(H, nan=0.0).clip(0, 1).astype("float32"))
        Mt = torch.from_numpy((~np.isnan(H)).astype("float32"))
        bce = torch.nn.BCEWithLogitsLoss(reduction="none")
        net.train()
        for _ in range(self.hp["epoques"]):
            ordre = torch.from_numpy(rng.permutation(n))
            for i in range(0, n, lot):
                b = ordre[i:i + lot]
                xb, yb, hb, mb = Zt[b].to(dev), dht[b].to(dev), Ht[b].to(dev), Mt[b].to(dev)
                logits = net(xb)
                somme = torch.sigmoid(logits).sum(dim=1)
                perte = (somme - yb).abs().mean()
                perte = perte + self.hp["poids_bce"] * (bce(logits, hb) * mb).sum() / mb.sum().clamp(min=1)
                opt.zero_grad()
                perte.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                opt.step()
                sched.step()
        net.eval()
        return net

    def _predire(self, net, Z: np.ndarray) -> np.ndarray:
        torch = _torch()
        out = []
        dev = next(net.parameters()).device   # celui de l'entraînement (repli CPU éventuel)
        with torch.no_grad():
            for i in range(0, len(Z), 4096):
                out.append(torch.sigmoid(net(torch.from_numpy(Z[i:i + 4096]).to(dev))).cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, 24), dtype="float32")

    @staticmethod
    def _jour(p: np.ndarray, cles: pd.DataFrame) -> pd.DataFrame:
        idx = pd.MultiIndex.from_frame(cles[CLES])
        return pd.DataFrame({"nn_somme": p.sum(axis=1), "nn_n05": (p > 0.5).sum(axis=1)}, index=idx)

    def fit_hors_pli(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
        _torch()
        from .gpu import device_torch
        self.device_ = device_torch()   # GPU seulement s'il passe l'essai isolé de src/gpu.py
        jours = jours.reset_index(drop=True)
        X, H = fenetres(hourly, jours, self.regime, self.rupture_continue)
        dh = pd.to_numeric(jours[TARGET], errors="coerce").to_numpy(float) if TARGET in jours \
            else np.nansum(H, axis=1)
        if np.isnan(dh).any():   # jour sans dh : somme des h disponibles (rare)
            dh = np.where(np.isnan(dh), np.nansum(H, axis=1), dh)
        plat = X.reshape(-1, X.shape[2])
        self.moy_ = np.nanmean(plat, axis=0).astype("float32")
        self.ect_ = (np.nanstd(plat, axis=0) + 1e-3).astype("float32")
        self.moy_ = np.nan_to_num(self.moy_)
        self.ect_ = np.nan_to_num(self.ect_, nan=1.0)
        Z = self._normaliser(X)
        p = np.full((len(Z), 24), np.nan, dtype="float32")
        stations = jours["station_id"].to_numpy()
        n_plis = min(self.n_plis, len(np.unique(stations)))
        if n_plis >= 2:
            for tr, va in GroupKFold(n_splits=n_plis).split(Z, groups=stations):
                net = self._entrainer(Z[tr], dh[tr], H[tr])
                p[va] = self._predire(net, Z[va])
        self.net_ = self._entrainer(Z, dh, H)
        if n_plis < 2:
            p = self._predire(self.net_, Z)
        return self._jour(p, jours)

    def variables(self, hourly: pd.DataFrame, jours: pd.DataFrame) -> pd.DataFrame:
        jours = jours.reset_index(drop=True)
        X, _ = fenetres(hourly.drop(columns=[HOURLY_TARGET], errors="ignore"), jours,
                        self.regime, self.rupture_continue)
        return self._jour(self._predire(self.net_, self._normaliser(X)), jours)


def joindre(X: pd.DataFrame, var: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les variables du réseau à X (NaN pour un jour absent)."""
    cle = pd.MultiIndex.from_frame(X[CLES])
    var = var[~var.index.duplicated()]
    return X.assign(**{c: var[c].reindex(cle).to_numpy() for c in COLONNES_JOUR})
