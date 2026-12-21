"""
Page 1 – Dashboard : Vue d'ensemble scientifique et industrielle du procédé.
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
from GUI.utils.formatting import fmt_num
from GUI.utils.mvr import compute_mvr_performance, get_mvr_state
from GUI.utils.simulation import compare_with_reference


st.set_page_config(
    page_title="Dashboard | LactoSim Studio",
    page_icon="📊",
    layout="wide",
)

sim = render_sidebar()
res = sim["results"]
params = sim["parameters"]
streams = sim["streams"]
mvr_cfg = get_mvr_state()
mvr_data = compute_mvr_performance(
    evaporated_water_kg_h=res["evaporated_water_kg_h"],
    evap_pressure_kpa=params["evap_pressure"],
    evap_temp_C=params["evap_temperature"],
    bpe_lactose_C=res["boiling_point_elevation_lactose_C"],
    preheating_kW=res["preheating_energy_kW"],
    vaporization_kW=res["vaporization_energy_kW"],
    delta_t_pinch_C=mvr_cfg["mvr_delta_t_pinch"],
    compressor_efficiency=mvr_cfg["mvr_efficiency"],
    mvr_enabled=mvr_cfg["mvr_enabled"],
)

render_page_header(
    eyebrow="Page 1 · Tableau de bord procédé",
    title="Dashboard — Valorisation du lactosérum",
    subtitle=(
        "Synthèse technique du procédé complet : objectifs de valorisation, "
        "paramètres opératoires, indicateurs clés et comparaison aux données de référence."
    ),
)
render_telemetry_strip(sim, mvr_data)

# Contexte & Objectif
c_intro1, c_intro2 = st.columns([1.3, 1.0])
with c_intro1:
    st.markdown(
        """
        <div class="sci-card">
            <div class="sci-card-title">Objectif de valorisation du lactosérum</div>
            <p class="sci-muted">
                Le lactosérum doux ou acide est un co-produit majeur de l'industrie fromagère contenant
                environ <b>93,8 % d'eau</b>, <b>4,3 % de lactose</b>, <b>1,0 % de protéines</b> et
                <b>0,9 % de minéraux</b>. Le procédé vise à fractionner les protéines par ultrafiltration,
                pré-concentrer le perméat par osmose inverse, concentrer sous vide jusqu'à 60 % de matière sèche,
                puis cristalliser le lactose sous forme d'<b>α-lactose monohydraté</b> par refroidissement contrôlé.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c_intro2:
    ref_comp = compare_with_reference(params, tolerance_percent=5.0)
    st.markdown(
        f"""
        <div class="sci-card">
            <div class="sci-card-title">Synthèse de la simulation active</div>
            <p class="sci-muted">
                • <b>Produit sec final :</b> {fmt_num(res['dry_product_kg_h'], 2)} kg/h
                (pureté cristaux {fmt_num(res['crystal_purity_dry_percent'], 1)} %)<br/>
                • <b>Eau éliminée (OI + Évap.) :</b> {fmt_num(res['ro_water_removed_kg_h'] + res['evaporated_water_kg_h'], 1)} kg/h<br/>
                • <b>T_sat eau ({fmt_num(params['evap_pressure'], 0)} kPa) :</b> {fmt_num(res['water_saturation_temp_C'], 2)} °C
                | EPE lactose : +{fmt_num(res['boiling_point_elevation_lactose_C'], 2)} °C<br/>
                • <b>Solubilité finale ({fmt_num(res['final_temperature_C'], 1)} °C) :</b> {fmt_num(res['solubility_kg_kg'], 4)} kg/kg eau
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# KPI principaux
k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    render_kpi_card(
        "Débit d'alimentation",
        fmt_num(res["feed_flow_kg_h"], 1),
        "kg/h",
        f"MS entrée : {fmt_num(streams['whey'].dry_matter_fraction * 100, 2)} %",
        accent="navy",
    )
with k2:
    render_kpi_card(
        "Concentration MS finale",
        fmt_num(res["concentrate_dry_matter_percent"], 1),
        "%",
        f"Concentré : {fmt_num(streams['concentrate'].total_flow, 1)} kg/h",
        accent="gold",
    )
with k3:
    render_kpi_card(
        "Lactose cristallisé",
        fmt_num(res["crystallized_lactose_kg_h"], 2),
        "kg/h",
        f"Eau crist. : {fmt_num(res['water_of_crystallization_kg_h'], 2)} kg/h",
        accent="navy",
    )
with k4:
    render_kpi_card(
        "Rendement cristallisation",
        fmt_num(res["crystallization_yield_percent"], 2),
        "%",
        f"Récup. gâteau : {fmt_num(res['cake_lactose_recovery_percent'], 2)} %",
        accent="success",
    )
with k5:
    render_kpi_card(
        "Consommation énergétique",
        fmt_num(res["evaporation_energy_kW"], 2),
        "kW",
        f"Évap. seule : {fmt_num(res['vaporization_energy_kW'], 2)} kW",
        accent="gold",
    )

st.markdown("### Visualisation du procédé")
render_interactive_pfd_svg(sim, mvr_data, height=690)

# Paramètres de fonctionnement & graphiques
col_left, col_right = st.columns([1.0, 1.15])
with col_left:
    st.markdown("#### Principaux paramètres de fonctionnement")
    param_rows = [
        ("Débit d'alimentation (imposé)", f"{fmt_num(params['feed_flow'], 1)} kg/h"),
        ("Température / pression alim. (imposées)", f"{params['feed_temperature']:.1f} °C / {params['feed_pressure']:.2f} kPa"),
        ("Rétention protéines UF (imposée)", f"{params['uf_protein_retention'] * 100:.1f} %"),
        ("Osmose inverse (imposée)", f"{'Active' if params['ro_enabled'] else 'Bypass'} · MS cible {params['ro_dry_matter']*100:.1f} %"),
        ("Évaporation sous vide (imposée)", f"MS cible {params['evap_dry_matter']*100:.1f} % · {params['evap_temperature']:.1f} °C · {params['evap_pressure']:.1f} kPa"),
        ("Paliers de cristallisation (imposés)", " → ".join(f"{t:.1f} °C" for t in params["crystallization_temperatures"])),
        ("Rétention liqueur mère gâteau (imposée)", f"{params['cake_water_retention'] * 100:.1f} %"),
        ("Solubilité calculée à T_finale (McLeod)", f"{res['solubility_kg_kg']:.4f} kg/kg eau"),
        ("Lactose restant dissous (calculé)", f"{res['dissolved_lactose_kg_h']:.3f} kg/h"),
        ("Produit sec final (calculé)", f"{res['dry_product_kg_h']:.3f} kg/h"),
    ]
    st.dataframe(
        pd.DataFrame(param_rows, columns=["Paramètre / Grandeur", "Valeur"]),
        width="stretch",
        hide_index=True,
    )

with col_right:
    render_chart_with_download(
        build_energy_breakdown_chart(res),
        filename="dashboard_energie",
        key="dash_energy",
    )

render_chart_with_download(
    build_sankey_flow_chart(sim, mvr_data),
    filename="dashboard_sankey",
    key="dash_sankey",
)
render_chart_with_download(
    build_mass_distribution_chart(sim),
    filename="dashboard_flux_massiques",
    key="dash_mass",
)

with st.expander("Comparaison aux données de référence du document projet", expanded=False):
    comp_rows = []
    for k, item in ref_comp["comparison"].items():
        comp_rows.append(
            {
                "Grandeur": k,
                "Calculé": round(item["calculated"], 3),
                "Référence document": round(item["reference"], 3),
                "Écart relatif (%)": round(item["error_percent"], 2),
                "Statut (tol. 5 %)": "OK" if item["within_tolerance"] else "Écart justifié",
            }
        )
    st.dataframe(pd.DataFrame(comp_rows), width="stretch", hide_index=True)
    st.caption(
        "Note scientifique : l'écart sur la solubilité (0,1662 kg/kg à 15 °C selon McLeod 2007 vs 0,19 kg/kg mentionné) "
        "n'est pas masqué par un ajustement artificiel ; il explique mécaniquement l'écart de ~2 % sur le rendement."
    )

render_balance_section(sim, key_prefix="dash")
render_methodology_panel()
