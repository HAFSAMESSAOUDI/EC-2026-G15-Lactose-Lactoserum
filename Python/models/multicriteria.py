"""
Évaluation multicritère et comparaison des filières de valorisation du lactosérum
en α-lactose monohydraté cristallisé.
"""

from copy import deepcopy
from typing import Dict, List

from Python.models.scenarios import DEFAULT_PARAMETERS
from Python.models.solver import simulate_process


WEIGHT_PRESETS: Dict[str, Dict[str, float]] = {
    "Équilibré": {
        "yield_purity": 40.0,
        "energy_sobriety": 25.0,
        "coproduct_recovery": 20.0,
        "simplicity": 15.0,
    },
    "Rendement Lactose Max": {
        "yield_purity": 60.0,
        "energy_sobriety": 15.0,
        "coproduct_recovery": 15.0,
        "simplicity": 10.0,
    },
    "Sobriété Énergétique": {
        "yield_purity": 25.0,
        "energy_sobriety": 50.0,
        "coproduct_recovery": 15.0,
        "simplicity": 10.0,
    },
}


def build_process_configurations(active_params: Dict) -> List[Dict]:
    """
    Construit les configurations de référence (Filières A, B, C) ainsi que
    la configuration active du jumeau numérique (Filière E).
    """
    base = deepcopy(DEFAULT_PARAMETERS)
    base["feed_flow"] = active_params.get("feed_flow", base["feed_flow"])
    base["feed_composition"] = deepcopy(
        active_params.get("feed_composition", base["feed_composition"])
    )

    cfg_standard = deepcopy(base)
    cfg_standard.update({
        "uf_protein_retention": 0.98,
        "ro_enabled": True,
        "ro_dry_matter": 0.20,
        "evap_dry_matter": 0.60,
        "evap_temperature": 71.0,
        "evap_pressure": 30.0,
        "crystallization_temperatures": [45.0, 30.0, 15.0],
        "cake_water_retention": 0.05,
    })

    cfg_high_yield = deepcopy(base)
    cfg_high_yield.update({
        "uf_protein_retention": 0.99,
        "ro_enabled": True,
        "ro_dry_matter": 0.24,
        "evap_dry_matter": 0.65,
        "evap_temperature": 68.0,
        "evap_pressure": 25.0,
        "crystallization_temperatures": [48.0, 34.0, 20.0, 10.0],
        "cake_water_retention": 0.03,
    })

    cfg_energy_saver = deepcopy(base)
    cfg_energy_saver.update({
        "uf_protein_retention": 0.97,
        "ro_enabled": True,
        "ro_dry_matter": 0.26,
        "evap_dry_matter": 0.56,
        "evap_temperature": 64.0,
        "evap_pressure": 22.0,
        "crystallization_temperatures": [42.0, 24.0],
        "cake_water_retention": 0.06,
    })

    return [
        {
            "id": "A",
            "name": "Filière A · Standard Industrielle (UF + OI 20 % + Évap 30 kPa)",
            "description": (
                "Filière de référence : ultrafiltration 98 %, pré-concentration OI à 20 % MS, "
                "évaporation sous vide 60 % MS et cristallisation 3 paliers (45 → 15 °C)."
            ),
            "tags": ["UF 98 %", "OI 20 % MS", "Évap 60 % MS", "3 paliers"],
            "parameters": cfg_standard,
            "is_current": False,
            "simplicity_score": 82.0,
        },
        {
            "id": "E",
            "name": "Filière E · Votre configuration actuelle",
            "description": (
                "Filière issue de vos réglages actuels du jumeau numérique et des "
                "modules unitaires actifs dans le simulateur."
            ),
            "tags": ["Personnalisée", "Temps réel"],
            "parameters": deepcopy(active_params),
            "is_current": True,
            "simplicity_score": 78.0,
        },
        {
            "id": "B",
            "name": "Filière B · Haut Rendement (OI 24 % + Évap 65 % + 4 paliers)",
            "description": (
                "Maximise la sursaturation et la récupération du lactose cristallisé "
                "via une concentration poussée à 65 % MS et un refroidissement jusqu'à 10 °C."
            ),
            "tags": ["UF 99 %", "OI 24 % MS", "Évap 65 % MS", "4 paliers"],
            "parameters": cfg_high_yield,
            "is_current": False,
            "simplicity_score": 62.0,
        },
        {
            "id": "C",
            "name": "Filière C · Sobriété Énergétique (OI 26 % + Évap 56 %)",
            "description": (
                "Déporte un maximum d'extraction d'eau vers l'osmose inverse (26 % MS) "
                "pour réduire la charge thermique de l'évaporateur sous vide."
            ),
            "tags": ["OI 26 % MS", "Évap 56 % MS", "2 paliers", "Basse T"],
            "parameters": cfg_energy_saver,
            "is_current": False,
            "simplicity_score": 90.0,
        },
    ]


def _clamp_score(val: float) -> float:
    return max(0.0, min(100.0, val))


def evaluate_multicriteria(
    active_params: Dict,
    weights: Dict[str, float],
) -> List[Dict]:
    """
    Simule et évalue chaque filière selon les pondérations fournies.
    Retourne la liste triée par score global décroissant (/100).
    """
    w_sum = sum(max(0.0, float(v)) for v in weights.values())
    if w_sum <= 0:
        norm_w = {k: 0.25 for k in ("yield_purity", "energy_sobriety", "coproduct_recovery", "simplicity")}
    else:
        norm_w = {k: max(0.0, float(weights.get(k, 0.0))) / w_sum for k in ("yield_purity", "energy_sobriety", "coproduct_recovery", "simplicity")}

    configs = build_process_configurations(active_params)
    evaluated: List[Dict] = []

    for cfg in configs:
        sim = simulate_process(cfg["parameters"])
        res = sim["results"]
        streams = sim["streams"]

        yield_pct = float(res["crystallization_yield_percent"])
        dry_flow = float(res["dry_product_kg_h"])
        evap_kw = float(res["evaporation_energy_kW"])
        feed_flow = max(1e-6, float(res["feed_flow_kg_h"]))

        # Pureté du lactose dans le produit sec (%)
        purity_pct = float(res["lactose_purity_dry_percent"])

        # Score rendement & pureté (0-100)
        yield_score = _clamp_score((yield_pct / 95.0) * 65.0 + (purity_pct / 100.0) * 35.0)

        # Score sobriété énergétique basé sur l'énergie spécifique (kWh / t lactosérum)
        spec_kwh_per_t = (evap_kw / feed_flow) * 1000.0
        energy_score = _clamp_score(100.0 - max(0.0, (spec_kwh_per_t - 45.0) * 0.55))

        # Score valorisation co-produits (protéines WPC + eau récupérée OI/condensat)
        prot_feed = max(1e-6, float(streams["whey"].flows["proteines"]))
        prot_rec_pct = (float(streams["retentate_uf"].flows["proteines"]) / prot_feed) * 100.0
        water_feed = max(1e-6, float(streams["whey"].flows["eau"]))
        water_rec_pct = (
            (float(streams["ro_water"].flows["eau"]) + float(streams["vapor"].flows["eau"])) / water_feed
        ) * 100.0
        coproduct_score = _clamp_score(0.55 * prot_rec_pct + 0.45 * water_rec_pct)

        simplicity_score = float(cfg["simplicity_score"])

        total_score = (
            norm_w["yield_purity"] * yield_score
            + norm_w["energy_sobriety"] * energy_score
            + norm_w["coproduct_recovery"] * coproduct_score
            + norm_w["simplicity"] * simplicity_score
        )

        evaluated.append({
            **cfg,
            "simulation": sim,
            "score": round(total_score, 1),
            "subscores": {
                "yield_purity": round(yield_score, 1),
                "energy_sobriety": round(energy_score, 1),
                "coproduct_recovery": round(coproduct_score, 1),
                "simplicity": round(simplicity_score, 1),
            },
            "kpis": {
                "dry_lactose_kg_h": round(dry_flow, 1),
                "yield_pct": round(yield_pct, 1),
                "evap_kw": round(evap_kw, 1),
                "purity_pct": round(purity_pct, 1),
            },
        })

    evaluated.sort(key=lambda item: item["score"], reverse=True)
    for idx, item in enumerate(evaluated, start=1):
        item["rank"] = idx

    return evaluated
