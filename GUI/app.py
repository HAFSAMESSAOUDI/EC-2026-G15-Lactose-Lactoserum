"""
Point d'entrée principal de l'application web Streamlit : LactoSim Studio.

Commande de lancement depuis la racine du dépôt :
    streamlit run GUI/app.py
"""

from pathlib import Path
import sys

import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from GUI.components.charts import (
    build_mass_distribution_chart,
    build_multistage_profile_chart,
    build_sankey_flow_chart,
    build_stage_contribution_chart,
    render_chart_with_download,
)
from GUI.components.equipment_visuals import render_interactive_pfd_svg
from GUI.components.metrics import (
    render_balance_section,
    render_kpi_card,
    render_methodology_panel,
    render_multicriteria_section,
    render_page_header,
    render_telemetry_strip,
)
from GUI.components.sidebar import render_sidebar
from GUI.components.viewer_3d import render_3d_plant_viewer
from GUI.utils.formatting import fmt_num
from GUI.utils.mvr import compute_mvr_performance, get_mvr_state


st.set_page_config(
    page_title="LactoSim Studio | Valorisation du lactosérum",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

sim = render_sidebar()
res = sim["results"]
params = sim["parameters"]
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
    eyebrow="Génie des Procédés Laitiers · Plateforme de Simulation",
    title="LactoSim Studio — Valorisation du lactosérum en α-lactose monohydraté",
    subtitle=(
        "Jumeau numérique temps réel couplant séparation membranaire (UF/OI), évaporation sous vide (+ MVR) "
        "et cristallisation thermodynamique contrôlée (McLeod 2007 · IAPWS-IF97 · Choi & Okos 1986)."
    ),
)
render_telemetry_strip(sim, mvr_data)

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    render_kpi_card(
        "Débit d'alimentation",
        fmt_num(res["feed_flow_kg_h"], 1),
        "kg/h",
        f"Lactose entrant : {fmt_num(sim['streams']['whey'].flows['lactose'], 1)} kg/h",
        accent="navy",
    )
with c2:
    render_kpi_card(
        "Matière sèche concentrat",
        fmt_num(res["concentrate_dry_matter_percent"], 1),
        "%",
        f"Eau évaporée : {fmt_num(res['evaporated_water_kg_h'], 1)} kg/h",
        accent="gold",
    )
with c3:
    render_kpi_card(
        "Lactose cristallisé",
        fmt_num(res["crystallized_lactose_kg_h"], 2),
        "kg/h",
        f"Monohydraté : {fmt_num(res['crystallized_monohydrate_kg_h'], 2)} kg/h",
        accent="navy",
    )
with c4:
    render_kpi_card(
        "Rendement cristallisation",
        fmt_num(res["crystallization_yield_percent"], 2),
        "%",
        f"Pureté cristaux : {fmt_num(res['crystal_purity_dry_percent'], 1)} %",
        accent="success",
    )
with c5:
    render_kpi_card(
        "Énergie d'évaporation",
        fmt_num(res["evaporation_energy_kW"], 2),
        "kW",
        f"Préch. {fmt_num(res['preheating_energy_kW'], 1)} + Vap. {fmt_num(res['vaporization_energy_kW'], 1)} kW",
        accent="gold",
    )

st.markdown("### Ateliers de simulation & accès rapide")
nav_cols = st.columns(3, gap="medium")
with nav_cols[0]:
    st.markdown(
        """
        <div class="sci-card">
            <div class="sci-card-title"><span>1–2 · Vue globale &amp; Flowsheet</span><span class="status-pill status-gold">PFD</span></div>
            <p class="sci-muted">
                Synthèse industrielle complète, schéma PFD interactif zoomable, coupes P&amp;ID
                des 7 opérations unitaires et vérification automatique des bilans matière.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    l1, l2 = st.columns(2)
    with l1:
        st.page_link("pages/1_Dashboard.py", label="Dashboard", icon="📊", width="stretch")
    with l2:
        st.page_link("pages/2_Process_Flow.py", label="Process Flow", icon="🔀", width="stretch")

with nav_cols[1]:
    st.markdown(
        """
        <div class="sci-card">
            <div class="sci-card-title"><span>3–4 · Opérations unitaires clés</span><span class="status-pill status-ok">Thermo</span></div>
            <p class="sci-muted">
                Simulateurs dédiés temps réel : évaporation sous vide + boucle MVR (Antoine, IF97, EPE)
                et cristallisation multi-paliers (McLeod 2007, Roetman &amp; Buma 1974).
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    l3, l4 = st.columns(2)
    with l3:
        st.page_link("pages/3_Evaporation.py", label="Évaporation", icon="♨️", width="stretch")
    with l4:
        st.page_link("pages/4_Crystallization.py", label="Cristallisation", icon="❄️", width="stretch")

with nav_cols[2]:
    st.markdown(
        """
        <div class="sci-card">
            <div class="sci-card-title"><span>5–7 · Jumeau, SLSQP &amp; Scénarios</span><span class="status-pill status-gold">Optim.</span></div>
            <p class="sci-muted">
                Pilotage couplé de l'usine complète, optimisation numérique sous contraintes (SLSQP)
                et laboratoire comparatif multi-scénarios avec export Excel/CSV.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    l5, l6, l7 = st.columns(3)
    with l5:
        st.page_link("pages/5_Digital_Twin.py", label="Jumeau", icon="🛰️", width="stretch")
    with l6:
        st.page_link("pages/6_Optimization.py", label="SLSQP", icon="🎯", width="stretch")
    with l7:
        st.page_link("pages/7_Scenarios.py", label="Scénarios", icon="🧪", width="stretch")

st.markdown(
    """
    <div class="sci-card" style="margin-top:0.35rem;">
        <div class="sci-card-title"><span>8 · Documentation scientifique, équations &amp; modèles</span><span class="status-pill status-ok">Référentiel</span></div>
        <p class="sci-muted" style="margin-bottom:0;">
            Formulaire complet et traçable des équations utilisées : bilans matière, Antoine (NIST), IAPWS-IF97,
            Choi &amp; Okos (1986), EPE, boucle MVR, McLeod (2007), Roetman &amp; Buma (1974), validation Whittier/Hudson,
            formulation SLSQP, score multicritère, hypothèses, limites et export Markdown/CSV.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.page_link(
    "pages/8_Documentation.py",
    label="Ouvrir la Documentation, Équations & Modèles",
    icon="📘",
    width="stretch",
)

st.markdown("### Schéma PFD interactif, diagramme de Sankey & visualisation 3D")
tab_pfd, tab_3d, tab_sankey, tab_mass = st.tabs([
    "Schéma PFD Interactif",
    "Jumeau 3D du Site",
    "Diagramme de Sankey",
    "Répartition par Composant",
])
with tab_pfd:
    render_interactive_pfd_svg(sim, mvr_data, height=690)
with tab_3d:
    render_3d_plant_viewer(sim, params, mvr_enabled=mvr_cfg["mvr_enabled"], height=580)
with tab_sankey:
    render_chart_with_download(
        build_sankey_flow_chart(sim, mvr_data),
        filename="sankey_lactose",
        key="home_sankey",
    )
with tab_mass:
    render_chart_with_download(
        build_mass_distribution_chart(sim),
        filename="repartition_massique",
        key="home_mass",
    )

st.markdown("### Profils multi-étapes et contribution à la valorisation")
col_prof, col_contrib = st.columns(2, gap="medium")
with col_prof:
    prof_mode_lbl = st.selectbox(
        "Échelle du profil de concentration",
        ["Tous (normalisé % du Brut)", "Débits massiques (kg/h) & MS (%)"],
        key="home_prof_mode",
        label_visibility="collapsed",
    )
    prof_mode = "normalized" if "normalisé" in prof_mode_lbl else "absolute"
    render_chart_with_download(
        build_multistage_profile_chart(sim, mode=prof_mode),
        filename="profil_concentration_lactose",
        key="home_multistage_prof",
    )
with col_contrib:
    st.markdown("<div style='height: 2.55rem;'></div>", unsafe_allow_html=True)
    render_chart_with_download(
        build_stage_contribution_chart(sim),
        filename="contribution_valorisation_lactose",
        key="home_stage_contrib",
    )

render_multicriteria_section(params, key_prefix="home_mc")
render_balance_section(sim, key_prefix="home")
render_methodology_panel()
