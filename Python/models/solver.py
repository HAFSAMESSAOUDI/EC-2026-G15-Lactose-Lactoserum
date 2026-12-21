"""
Solveur global du procédé de valorisation du lactosérum
en lactose cristallisé (α-lactose monohydraté).

Étapes modélisées :
1. Alimentation en lactosérum
2. Ultrafiltration (rétention des protéines)
3. Osmose inverse (concentration partielle optionnelle)
4. Évaporation sous vide (bilan matière + préchauffage + vaporisation + EPE)
5. Cristallisation par refroidissement étagé (équilibre solide-liquide
   de McLeod 2007 avec stœchiométrie de l'α-lactose monohydraté)
6. Séparation solide-liquide (gâteau humide + liqueur mère avec rétention)
7. Séchage conceptuel de l'eau libre entraînée (produit sec non pur à 100 %)
"""

from copy import deepcopy
from typing import Dict, List, Optional

from Python.models.balances import COMPONENTS, Stream, check_mass_balance
from Python.models.scenarios import DEFAULT_PARAMETERS, validate_parameters
from Python.models.sol_liq_eq import (
    calculate_cake_separation,
    calculate_crystallization_yield,
    calculate_multistage_crystallization,
)
from Python.models.thermodynamics import (
    calculate_boiling_point_elevation,
    calculate_crystallization_heat,
    calculate_mixture_cp,
    calculate_sensible_heat,
    calculate_total_evaporation_energy,
)


def simulate_process(parameters: Optional[Dict] = None) -> Dict:
    """Simule l'ensemble des étapes du procédé avec vérification complète des bilans."""
    p = deepcopy(DEFAULT_PARAMETERS)

    if parameters is not None:
        if not isinstance(parameters, dict):
            raise TypeError("parameters doit être un dictionnaire.")
        p.update(deepcopy(parameters))

    validate_parameters(p)

    warnings: List[str] = []

    # 1. Alimentation en lactosérum
    feed_flow = float(p["feed_flow"])
    comp = p["feed_composition"]
    whey = Stream(
        "WHEY",
        {c: float(comp.get(c, 0.0)) * feed_flow for c in COMPONENTS},
    )

    # 2. Ultrafiltration : rétention sélective des protéines
    protein_retention = float(p["uf_protein_retention"])
    retentate_uf = Stream(
        "RETENTAT_UF",
        {
            "eau": 0.0,
            "lactose": 0.0,
            "proteines": whey.flows["proteines"] * protein_retention,
            "mineraux": 0.0,
        },
    )
    permeate_uf = Stream(
        "PERMEAT_UF",
        {
            "eau": whey.flows["eau"],
            "lactose": whey.flows["lactose"],
            "proteines": whey.flows["proteines"] * (1.0 - protein_retention),
            "mineraux": whey.flows["mineraux"],
        },
    )

    # 3. Osmose inverse
    dm_uf = permeate_uf.dry_matter_flow
    if dm_uf <= 0.0:
        raise ValueError(
            "Le perméat d'ultrafiltration ne contient aucune matière sèche."
        )

    if p["ro_enabled"]:
        if p["ro_mode"] == "target_dry_matter":
            target_ro_dm = float(p["ro_dry_matter"])
            target_ro_total = dm_uf / target_ro_dm
            target_ro_water = target_ro_total - dm_uf
            removed_water = permeate_uf.flows["eau"] - target_ro_water
            if removed_water < -1e-9:
                raise ValueError(
                    f"La matière sèche RO cible ({target_ro_dm * 100:.2f} %) est "
                    f"inférieure à celle du perméat UF ({permeate_uf.dry_matter_fraction * 100:.2f} %)."
                )
            removed_water = max(removed_water, 0.0)
        else:
            removed_water = permeate_uf.flows["eau"] * float(
                p["ro_water_removal_fraction"]
            )
    else:
        removed_water = 0.0

    ro_water_removal_fraction_actual = (
        removed_water / permeate_uf.flows["eau"]
        if permeate_uf.flows["eau"] > 0.0
        else 0.0
    )

    ro_water = Stream("EAU_RO", {"eau": removed_water})
    permeate_ro = Stream(
        "PERMEAT_RO",
        {
            "eau": max(permeate_uf.flows["eau"] - removed_water, 0.0),
            "lactose": permeate_uf.flows["lactose"],
            "proteines": permeate_uf.flows["proteines"],
            "mineraux": permeate_uf.flows["mineraux"],
        },
    )

    # 4. Évaporation sous vide
    dry_matter_ro = permeate_ro.dry_matter_flow
    target_evap_dm = float(p["evap_dry_matter"])
    target_total_flow = dry_matter_ro / target_evap_dm
    target_water = target_total_flow - dry_matter_ro
    evaporated_water = permeate_ro.flows["eau"] - target_water

    if evaporated_water < -1e-9:
        raise ValueError(
            f"La matière sèche cible à l'évaporateur ({target_evap_dm * 100:.2f} %) est "
            f"inférieure à celle de son alimentation ({permeate_ro.dry_matter_fraction * 100:.2f} %)."
        )
    evaporated_water = max(evaporated_water, 0.0)

    vapor = Stream("VAPEUR", {"eau": evaporated_water})
    concentrate = Stream(
        "CONCENTRE",
        {
            "eau": target_water,
            "lactose": permeate_ro.flows["lactose"],
            "proteines": permeate_ro.flows["proteines"],
            "mineraux": permeate_ro.flows["mineraux"],
        },
    )

    # Élévation du point d'ébullition du concentrat
    if concentrate.flows["eau"] > 0.0:
        bpe = calculate_boiling_point_elevation(
            lactose_mass=concentrate.flows["lactose"],
            water_mass=concentrate.flows["eau"],
            mineral_mass=concentrate.flows["mineraux"],
        )
    else:
        bpe = {
            "lactose_molality_mol_kg": 0.0,
            "bpe_lactose_C": 0.0,
            "bpe_minerals_estimate_C": 0.0,
            "bpe_total_ideal_C": 0.0,
        }

    # 5. Cristallisation par refroidissement étagé (α-lactose monohydraté)
    multistage = calculate_multistage_crystallization(
        lactose_mass=concentrate.flows["lactose"],
        water_mass=concentrate.flows["eau"],
        temperatures=p["crystallization_temperatures"],
        account_for_hydration=p["account_for_hydration"],
    )
    final_cryst = multistage["final"]
    final_temperature = float(p["crystallization_temperatures"][-1])

    crystal_anhydrous = final_cryst["crystallized_lactose_kg"]
    crystal_monohydrate = final_cryst["crystallized_monohydrate_kg"]
    water_of_cryst = final_cryst["water_of_crystallization_kg"]
    dissolved_lactose = final_cryst["dissolved_lactose_kg"]

    # 6. Séparation solide-liquide (gâteau humide / liqueur mère)
    separation = calculate_cake_separation(
        cryst_result=final_cryst,
        protein_mass=concentrate.flows["proteines"],
        mineral_mass=concentrate.flows["mineraux"],
        mother_liquor_retention=float(p["cake_water_retention"]),
    )

    cake = Stream("GATEAU", separation["cake"])
    mother_liquor = Stream("LIQUEUR_MERE", separation["mother_liquor"])
    dry_product = Stream("PRODUIT_SEC", separation["dry_product"])
    dryer_vapor = Stream("VAPEUR_SECHEUR", separation["dryer_vapor"])

    # 7. Énergie d'évaporation (pression réelle sous vide + Cp thermique)
    cp_temp = (
        0.5 * (float(p["feed_temperature"]) + float(p["evap_temperature"]))
        if p["use_temp_dependent_cp"]
        else None
    )
    cp_feed_evap = calculate_mixture_cp(
        permeate_ro.mass_fractions,
        temperature_C=cp_temp,
    )

    energy = calculate_total_evaporation_energy(
        evaporated_water_flow=evaporated_water,
        feed_flow=permeate_ro.total_flow,
        cp=cp_feed_evap,
        initial_temp=float(p["feed_temperature"]),
        evaporation_temp=float(p["evap_temperature"]),
        pressure_kpa=float(p["evap_pressure"]),
    )

    effective_evap_temp = energy["water_saturation_temp_C"] + bpe["bpe_lactose_C"]
    is_boiling_feasible = float(p["evap_temperature"]) >= energy["water_saturation_temp_C"]

    if not is_boiling_feasible:
        warnings.append(
            f"La température d'évaporation ({p['evap_temperature']:.2f} °C) est "
            f"inférieure à T_sat de l'eau pure à {p['evap_pressure']:.2f} kPa "
            f"({energy['water_saturation_temp_C']:.2f} °C)."
        )
    if float(p["feed_temperature"]) > float(p["evap_temperature"]):
        warnings.append(
            "La température d'alimentation dépasse la température d'évaporation "
            "(détente flash non modélisée explicitement)."
        )
    if final_temperature > float(p["evap_temperature"]):
        warnings.append(
            "La température finale de cristallisation dépasse la température d'évaporation."
        )

    # Énergie de refroidissement et chaleur exothermique de cristallisation
    cp_conc_temp = (
        0.5 * (float(p["evap_temperature"]) + final_temperature)
        if p["use_temp_dependent_cp"]
        else None
    )
    cp_conc = calculate_mixture_cp(
        concentrate.mass_fractions,
        temperature_C=cp_conc_temp,
    )
    cooling_power_kW = calculate_sensible_heat(
        mass_flow=concentrate.total_flow,
        cp=cp_conc,
        initial_temp=float(p["evap_temperature"]),
        final_temp=final_temperature,
    )
    crystallization_heat_kW = (
        calculate_crystallization_heat(crystal_monohydrate)
        if p["account_for_hydration"]
        else 0.0
    )

    # 8. Rendements
    yield_percent = (
        calculate_crystallization_yield(
            concentrate.flows["lactose"], crystal_anhydrous
        )
        if concentrate.flows["lactose"] > 0.0
        else 0.0
    )

    # 9. Bilans matière (par étape et sur l'enveloppe globale)
    uf_balance = check_mass_balance([whey], [retentate_uf, permeate_uf])
    ro_balance = check_mass_balance([permeate_uf], [ro_water, permeate_ro])
    evaporation_balance = check_mass_balance([permeate_ro], [vapor, concentrate])
    crystallization_balance = check_mass_balance(
        [concentrate], [cake, mother_liquor]
    )
    drying_balance = check_mass_balance([cake], [dryer_vapor, dry_product])

    if p["include_drying"]:
        global_outlets = [retentate_uf, ro_water, vapor, mother_liquor, dryer_vapor, dry_product]
    else:
        global_outlets = [retentate_uf, ro_water, vapor, mother_liquor, cake]

    global_balance = check_mass_balance([whey], global_outlets)

    return {
        "parameters": p,
        "streams": {
            "whey": whey,
            "retentate_uf": retentate_uf,
            "permeate_uf": permeate_uf,
            "ro_water": ro_water,
            "permeate_ro": permeate_ro,
            "vapor": vapor,
            "concentrate": concentrate,
            "cake": cake,
            "mother_liquor": mother_liquor,
            "dry_product": dry_product,
            "dryer_vapor": dryer_vapor,
        },
        "results": {
            "feed_flow_kg_h": whey.total_flow,
            "ro_water_removed_kg_h": removed_water,
            "ro_water_removal_percent": ro_water_removal_fraction_actual * 100.0,
            "ro_dry_matter_percent": permeate_ro.dry_matter_fraction * 100.0,
            "evaporated_water_kg_h": evaporated_water,
            "concentrate_dry_matter_percent": concentrate.dry_matter_fraction * 100.0,
            "crystallized_lactose_kg_h": crystal_anhydrous,
            "crystallized_monohydrate_kg_h": crystal_monohydrate,
            "water_of_crystallization_kg_h": water_of_cryst,
            "dissolved_lactose_kg_h": dissolved_lactose,
            "free_water_after_cryst_kg_h": final_cryst["free_water_kg"],
            "cake_flow_kg_h": cake.total_flow,
            "cake_lactose_kg_h": cake.flows["lactose"],
            "dry_product_kg_h": dry_product.total_flow,
            "mother_liquor_kg_h": mother_liquor.total_flow,
            "mother_liquor_lactose_kg_h": mother_liquor.flows["lactose"],
            "crystallization_yield_percent": yield_percent,
            "cake_lactose_recovery_percent": separation["metrics"][
                "cake_lactose_recovery_percent"
            ],
            "crystal_purity_dry_percent": separation["metrics"][
                "crystal_purity_dry_percent"
            ],
            "lactose_purity_dry_percent": separation["metrics"][
                "lactose_purity_dry_percent"
            ],
            "wet_cake_moisture_percent": separation["metrics"][
                "wet_cake_moisture_percent"
            ],
            "final_temperature_C": final_temperature,
            "solubility_kg_kg": final_cryst["solubility_kg_per_kg_water"],
            "solid_phase": final_cryst["solid_phase"],
            "evap_feed_cp_kJ_kgK": cp_feed_evap,
            "water_saturation_temp_C": energy["water_saturation_temp_C"],
            "latent_heat_kJ_kg": energy["latent_heat_kJ_kg"],
            "boiling_point_elevation_lactose_C": bpe["bpe_lactose_C"],
            "boiling_point_elevation_minerals_est_C": bpe["bpe_minerals_estimate_C"],
            "boiling_point_elevation_total_ideal_C": bpe["bpe_total_ideal_C"],
            "effective_evaporation_temp_C": effective_evap_temp,
            "is_boiling_feasible": is_boiling_feasible,
            "evaporation_energy_kW": energy["total_kW"],
            "preheating_energy_kW": energy["preheating_kW"],
            "vaporization_energy_kW": energy["evaporation_kW"],
            "cooling_energy_kW": cooling_power_kW,
            "crystallization_heat_kW": crystallization_heat_kW,
        },
        "crystallization_stages": multistage["stages"],
        "balances": {
            "ultrafiltration": uf_balance,
            "reverse_osmosis": ro_balance,
            "evaporation": evaporation_balance,
            "crystallization": crystallization_balance,
            "drying": drying_balance,
            "global": global_balance,
        },
        "warnings": warnings,
    }
