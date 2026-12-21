"""
Page 5 – Digital Twin : Jumeau numérique global couplé du procédé.
"""

from pathlib import Path
import sys

import pandas as pd
import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from GUI.components.charts import (
    build_energy_breakdown_chart,
    build_mass_distribution_chart,
    build_sankey_flow_chart,
    render_chart_with_download,
)
from GUI.components.equipment_visuals import render_interactive_pfd_svg
from GUI.components.metrics import (
    render_balance_section,
    render_kpi_card,
    render_methodology_panel,
    render_page_header,
    render_telemetry_strip,
)
from GUI.components.sidebar import render_sidebar
from GUI.components.viewer_3d import render_3d_plant_viewer
from GUI.utils.formatting import fmt_num
from GUI.utils.mvr import compute_mvr_performance, get_mvr_state, set_mvr_state
from GUI.utils.simulation import (
    get_active_params,
    run_simulation,
    set_active_params,
    verify_units_and_limits,
)


st.set_page_config(
    page_title="Digital Twin | LactoSim Studio",
    page_icon="🛰️",
    layout="wide",
)

render_sidebar()
p = get_active_params()

render_page_header(
    eyebrow="Page 5 · Jumeau numérique global",
    title="Digital Twin — Simulation couplée de l'usine",
    subtitle=(
        "Modifiez l'ensemble des paramètres opératoires de la chaîne UF → OI → Évaporation → "
        "Cristallisation → Séparation → Séchage et observez immédiatement les bilans, "
        "rendements, consommations énergétiques et alertes physiques."
    ),
)

col_ctrl, col_main = st.columns([1.0, 1.75])

with col_ctrl:
    st.markdown("#### Poste de pilotage opératoire")

    with st.expander("1. Alimentation & Ultrafiltration", expanded=True):
        feed_flow = st.number_input("Débit lactosérum (kg/h)", 100.0, 50000.0, float(p["feed_flow"]), 50.0, key="dt_ff")
        feed_temp = st.slider("Température alimentation (°C)", 4.0, 60.0, float(p["feed_temperature"]), 1.0, key="dt_ft")
        uf_ret = st.slider("Rétention protéines UF (%)", 50.0, 100.0, float(p["uf_protein_retention"] * 100.0), 0.5, key="dt_uf")

    with st.expander("2. Osmose inverse & Évaporation", expanded=True):
        ro_enabled = st.checkbox("Osmose inverse active", value=bool(p["ro_enabled"]), key="dt_ro_on")
        ro_dm = st.slider("MS cible sortie OI (%)", 6.0, 35.0, float(p["ro_dry_matter"] * 100.0), 0.5, disabled=not ro_enabled, key="dt_ro_dm")
        evap_dm = st.slider("MS cible sortie évaporateur (%)", 25.0, 78.0, float(p["evap_dry_matter"] * 100.0), 0.5, key="dt_ev_dm")
        evap_p = st.slider("Pression évaporateur (kPa)", 5.0, 101.3, float(p["evap_pressure"]), 1.0, key="dt_ev_p")
        evap_t = st.slider("Température évaporateur (°C)", 30.0, 100.0, float(p["evap_temperature"]), 0.5, key="dt_ev_t")
        mvr_cfg = get_mvr_state()
        dt_mvr_on = st.toggle("Boucle MVR active", value=mvr_cfg["mvr_enabled"], key="dt_mvr_on")
        if dt_mvr_on != mvr_cfg["mvr_enabled"]:
            set_mvr_state(dt_mvr_on, mvr_cfg["mvr_delta_t_pinch"], mvr_cfg["mvr_efficiency"])

    with st.expander("3. Cristallisation, Séparation & Séchage", expanded=True):
        t1 = st.slider("Palier 1 (°C)", 30.0, 75.0, float(p["crystallization_temperatures"][0]), 1.0, key="dt_t1")
        t2 = st.slider("Palier 2 (°C)", 15.0, 50.0, float(p["crystallization_temperatures"][1] if len(p["crystallization_temperatures"]) > 1 else 30.0), 1.0, key="dt_t2")
        t3 = st.slider("Palier final (°C)", 2.0, 35.0, float(p["crystallization_temperatures"][-1]), 1.0, key="dt_t3")
        cake_ret = st.slider("Liqueur mère retenue gâteau (%)", 0.0, 25.0, float(p["cake_water_retention"] * 100.0), 0.5, key="dt_ret")
        include_dry = st.checkbox("Inclure séchage final", value=bool(p["include_drying"]), key="dt_dry")
        use_cp_t = st.checkbox("Cp(T) Choi & Okos (1986)", value=bool(p["use_temp_dependent_cp"]), key="dt_cpt")
        use_hyd = st.checkbox("Hydratation α-monohydraté", value=bool(p["account_for_hydration"]), key="dt_hyd")

    new_params = dict(p)
    new_params.update(
        {
            "feed_flow": float(feed_flow),
            "feed_temperature": float(feed_temp),
            "uf_protein_retention": float(uf_ret / 100.0),
            "ro_enabled": bool(ro_enabled),
            "ro_mode": "target_dry_matter",
            "ro_dry_matter": float(ro_dm / 100.0),
            "evap_dry_matter": float(evap_dm / 100.0),
            "evap_pressure": float(evap_p),
            "evap_temperature": float(evap_t),
            "crystallization_temperatures": [float(t1), float(t2), float(t3)],
            "cake_water_retention": float(cake_ret / 100.0),
            "include_drying": bool(include_dry),
            "use_temp_dependent_cp": bool(use_cp_t),
            "account_for_hydration": bool(use_hyd),
        }
    )

    if st.button("Synchroniser ces réglages avec la session", type="primary", width="stretch"):
        try:
            set_active_params(new_params)
            st.success("Jumeau numérique synchronisé.")
            st.rerun()
        except Exception as exc:
            st.error(f"Paramètres invalides : {exc}")

with col_main:
    try:
        sim = run_simulation(new_params)
        unit_status = verify_units_and_limits(new_params)
    except Exception as exc:
        st.error(f"Alerte de cohérence physique — simulation impossible : {exc}")
        st.stop()

    res = sim["results"]
    streams = sim["streams"]
    mvr_cfg_now = get_mvr_state()
    mvr_data = compute_mvr_performance(
        evaporated_water_kg_h=res["evaporated_water_kg_h"],
        evap_pressure_kpa=new_params["evap_pressure"],
        evap_temp_C=new_params["evap_temperature"],
        bpe_lactose_C=res["boiling_point_elevation_lactose_C"],
        preheating_kW=res["preheating_energy_kW"],
        vaporization_kW=res["vaporization_energy_kW"],
        delta_t_pinch_C=mvr_cfg_now["mvr_delta_t_pinch"],
        compressor_efficiency=mvr_cfg_now["mvr_efficiency"],
        mvr_enabled=mvr_cfg_now["mvr_enabled"],
    )

    # Alertes physiques
    render_telemetry_strip(sim, mvr_data)
    if sim["warnings"]:
        for w in sim["warnings"]:
            st.warning(f"Alerte procédé : {w}")
    if not unit_status["all_checks_passed"]:
        failed = [k for k, v in unit_status["checks"].items() if not v]
        st.warning(f"Contrôles physiques signalés : {', '.join(failed)}")

    # KPI globaux
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            "Produit sec final",
            fmt_num(res["dry_product_kg_h"], 2),
            "kg/h",
            f"Pureté cristaux : {res['crystal_purity_dry_percent']:.1f} %",
            accent="navy",
        )
    with k2:
        render_kpi_card(
            "Rendement lactose",
            fmt_num(res["crystallization_yield_percent"], 2),
            "%",
            f"Récup. gâteau : {res['cake_lactose_recovery_percent']:.1f} %",
            accent="success",
        )
    with k3:
        render_kpi_card(
            "Énergie évaporation",
            fmt_num(res["evaporation_energy_kW"], 2),
            "kW",
            f"T_sat = {res['water_saturation_temp_C']:.1f} °C | EPE +{res['boiling_point_elevation_lactose_C']:.2f} °C",
            accent="gold",
        )
    with k4:
        lactose_in = streams["whey"].flows["lactose"]
        global_recovery = (streams["dry_product"].flows["lactose"] / lactose_in * 100.0) if lactose_in > 0 else 0.0
        render_kpi_card(
            "Récup. globale lactose",
            fmt_num(global_recovery, 2),
            "%",
            f"Liqueur mère : {streams['mother_liquor'].flows['lactose']:.2f} kg/h",
            accent="navy",
        )

    dt_tab_pfd, dt_tab_3d = st.tabs(["Schéma PFD interactif", "Visualisation 3D du site"])
    with dt_tab_pfd:
        render_interactive_pfd_svg(sim, mvr_data, height=620)
    with dt_tab_3d:
        render_3d_plant_viewer(sim, new_params, mvr_enabled=mvr_cfg_now["mvr_enabled"], height=520, initial_stage="line")

    c_g1, c_g2 = st.columns(2)
    with c_g1:
        render_chart_with_download(
            build_sankey_flow_chart(sim, mvr_data),
            filename="digital_twin_sankey",
            key="dt_sankey",
        )
    with c_g2:
        render_chart_with_download(
            build_energy_breakdown_chart(res),
            filename="digital_twin_energie",
            key="dt_energy",
        )

# Tableau synthétique des unités
unit_summary = pd.DataFrame(
    [
        {"Unité": "Ultrafiltration", "Entrée (kg/h)": round(streams["whey"].total_flow, 2), "Sortie principale (kg/h)": round(streams["permeate_uf"].total_flow, 2), "Rejet / Sous-produit (kg/h)": round(streams["retentate_uf"].total_flow, 2), "MS sortie (%)": round(streams["permeate_uf"].dry_matter_fraction * 100, 2)},
        {"Unité": "Osmose inverse", "Entrée (kg/h)": round(streams["permeate_uf"].total_flow, 2), "Sortie principale (kg/h)": round(streams["permeate_ro"].total_flow, 2), "Rejet / Sous-produit (kg/h)": round(streams["ro_water"].total_flow, 2), "MS sortie (%)": round(streams["permeate_ro"].dry_matter_fraction * 100, 2)},
        {"Unité": "Évaporation sous vide", "Entrée (kg/h)": round(streams["permeate_ro"].total_flow, 2), "Sortie principale (kg/h)": round(streams["concentrate"].total_flow, 2), "Rejet / Sous-produit (kg/h)": round(streams["vapor"].total_flow, 2), "MS sortie (%)": round(streams["concentrate"].dry_matter_fraction * 100, 2)},
        {"Unité": "Cristallisation + Sép.", "Entrée (kg/h)": round(streams["concentrate"].total_flow, 2), "Sortie principale (kg/h)": round(streams["cake"].total_flow, 2), "Rejet / Sous-produit (kg/h)": round(streams["mother_liquor"].total_flow, 2), "MS sortie (%)": round(streams["cake"].dry_matter_fraction * 100, 2)},
        {"Unité": "Séchage", "Entrée (kg/h)": round(streams["cake"].total_flow, 2), "Sortie principale (kg/h)": round(streams["dry_product"].total_flow, 2), "Rejet / Sous-produit (kg/h)": round(streams["dryer_vapor"].total_flow, 2), "MS sortie (%)": round(streams["dry_product"].dry_matter_fraction * 100, 2)},
    ]
)
st.markdown("#### Synthèse par opération unitaire")
st.dataframe(unit_summary, width="stretch", hide_index=True)

render_balance_section(sim, key_prefix="dt")
render_methodology_panel()
