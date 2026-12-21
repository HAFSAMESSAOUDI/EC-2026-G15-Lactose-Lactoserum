"""
Page 8 – Documentation scientifique, équations et modèles du procédé.

Regroupe l'ensemble des équations, corrélations, constantes, hypothèses,
limites physiques et références effectivement implémentées dans
`Python/models/` et `GUI/utils/`, avec applications numériques en direct
sur la simulation active.
"""

from pathlib import Path
import sys
from typing import Dict, List

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from GUI.components.charts import (
    GOLD,
    NAVY,
    NAVY_MID,
    RUST,
    TEAL,
    apply_scientific_layout,
    render_chart_with_download,
    style_secondary_yaxis,
)
from GUI.components.metrics import (
    render_kpi_card,
    render_page_header,
    render_telemetry_strip,
)
from GUI.components.sidebar import render_sidebar
from GUI.utils.formatting import fmt_num, to_csv_bytes
from GUI.utils.mvr import (
    _GAMMA_STEAM,
    _R_STEAM_KJ_KG_K,
    compute_mvr_performance,
    get_mvr_state,
)
from GUI.utils.simulation import (
    calculate_component_cp,
    calculate_latent_heat_water,
    calculate_mutarotation_ratio,
    calculate_solubility,
    calculate_water_saturation_pressure,
)
from Python.models.balances import COMPONENTS, DRY_MATTER_COMPONENTS
from Python.models.multicriteria import WEIGHT_PRESETS, build_process_configurations
from Python.models.scenarios import DEFAULT_PARAMETERS
from Python.models.sol_liq_eq import (
    ALPHA_BETA_TRANSITION_TEMP_C,
    DOCUMENT_REFERENCE_SOLUBILITY,
    DOCUMENT_REFERENCE_TEMPERATURE,
    EXPERIMENTAL_SOLUBILITY_DATA,
    MCLEOD_A,
    MCLEOD_B,
    MIN_VALID_TEMP_C as SOL_MIN_TEMP_C,
    MOLAR_MASS_LACTOSE_ANHYDROUS,
    MOLAR_MASS_LACTOSE_MONOHYDRATE,
    MOLAR_MASS_WATER,
    MONOHYDRATE_TO_ANHYDROUS_RATIO,
    MUTAROTATION_A,
    MUTAROTATION_B,
    WATER_OF_CRYSTALLIZATION_RATIO,
)
from Python.models.thermodynamics import (
    CP_LACTOSE,
    CP_LACTOSE_DISSOLVED_REF,
    CP_MINERALS,
    CP_PROTEIN,
    CP_WATER,
    HEAT_OF_CRYSTALLIZATION_ALPHA_MONO,
    LATENT_HEAT_WATER,
    MAX_VALID_PRESSURE_KPA,
    MAX_VALID_TEMP_C,
    MIN_VALID_PRESSURE_KPA,
    MIN_VALID_TEMP_C,
    MOLAR_MASS_LACTOSE_ANHYDROUS_KG,
    REFERENCE_TEMPERATURE,
    WATER_EBULLIOSCOPIC_CONSTANT,
    _ANTOINE_A,
    _ANTOINE_B,
    _ANTOINE_C,
    _HFG_C0,
    _HFG_C1,
    _HFG_C2,
)


st.set_page_config(
    page_title="Documentation & Équations | LactoSim Studio",
    page_icon="📘",
    layout="wide",
)


def _eq_card(
    title: str,
    tags: List[tuple],
    description: str,
    latex_expr: str = "",
    note: str = "",
    accent: str = "",
) -> None:
    """Affiche une carte d'équation scientifique cohérente avec la charte sombre."""
    accent_cls = f"eq-{accent}" if accent in ("gold", "teal", "emerald", "amber") else ""
    badges_html = "".join(
        f'<span class="eq-tag {cls}">{label}</span>' for label, cls in tags
    )
    note_html = f'<div class="eq-meta">{note}</div>' if note else ""
    st.markdown(
        f"""
        <div class="eq-card {accent_cls}">
            <div class="eq-header">
                <div class="eq-title">{title}</div>
                <div class="eq-badges">{badges_html}</div>
            </div>
            <div class="eq-meta">{description}</div>
            {note_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
    if latex_expr:
        st.latex(latex_expr)


def _build_vapor_curve_fig(t_sat_active: float, p_active_kpa: float, h_fg_active: float) -> go.Figure:
    """Courbes interactives Antoine P_sat(T) et IAPWS-IF97 h_fg(T) (0–100 °C)."""
    temps = np.linspace(0.0, 100.0, 201)
    psats = [calculate_water_saturation_pressure(float(t)) for t in temps]
    hfgs = [calculate_latent_heat_water(float(t)) for t in temps]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=temps,
            y=psats,
            mode="lines",
            name="P_sat(T) — Antoine NIST (kPa)",
            line=dict(color=NAVY, width=2.8),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=temps,
            y=hfgs,
            mode="lines",
            name="h_fg(T) — IAPWS-IF97 (kJ/kg)",
            line=dict(color=GOLD, width=2.6, dash="dash"),
            yaxis="y2",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[t_sat_active],
            y=[p_active_kpa],
            mode="markers+text",
            name="Point opératoire (P_évap, T_sat)",
            text=[f"  {t_sat_active:.1f} °C / {p_active_kpa:.1f} kPa"],
            textposition="top left",
            marker=dict(color=TEAL, size=11, symbol="diamond", line=dict(color="#F1F5F9", width=1.2)),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[t_sat_active],
            y=[h_fg_active],
            mode="markers",
            name=f"h_fg actif ({h_fg_active:.1f} kJ/kg)",
            marker=dict(color=RUST, size=9, symbol="circle", line=dict(color="#F1F5F9", width=1)),
            yaxis="y2",
        )
    )

    apply_scientific_layout(
        fig,
        title="Propriétés vapeur d'eau pure : Antoine (NIST) & IAPWS-IF97 (0–100 °C)",
        xaxis_title="Température T (°C)",
        yaxis_title="Pression de vapeur saturante P_sat (kPa)",
        height=430,
    )
    style_secondary_yaxis(fig, "Chaleur latente h_fg (kJ/kg)", color=GOLD)
    return fig


def _build_cp_curve_fig(t_cp_active: float) -> go.Figure:
    """Courbes Cp(T) selon Choi & Okos (1986) pour les 4 composants."""
    temps = np.linspace(0.0, 100.0, 101)
    styles = [
        ("eau", "Eau (liquide)", NAVY),
        ("proteines", "Protéines", TEAL),
        ("lactose", "Lactose (glucide)", GOLD),
        ("mineraux", "Minéraux (cendres)", RUST),
    ]
    fig = go.Figure()
    for comp, label, color in styles:
        cps = [calculate_component_cp(comp, float(t)) for t in temps]
        fig.add_trace(
            go.Scatter(
                x=temps,
                y=cps,
                mode="lines",
                name=label,
                line=dict(color=color, width=2.5),
            )
        )
    fig.add_vline(
        x=t_cp_active,
        line_dash="dot",
        line_color="#CBD5E1",
        annotation_text=f"T_moy préch. ({t_cp_active:.1f} °C)",
        annotation_font_color="#CBD5E1",
    )
    apply_scientific_layout(
        fig,
        title="Capacités thermiques massiques Cp(T) — Choi & Okos (1986)",
        xaxis_title="Température T (°C)",
        yaxis_title="Cp (kJ/(kg·K))",
        height=410,
    )
    return fig


def _build_solubility_validation_fig(final_temp_C: float, final_sol: float) -> go.Figure:
    """Courbes de solubilité McLeod (2007) et anomères α/β vs Whittier/Hudson."""
    temps = np.linspace(0.0, ALPHA_BETA_TRANSITION_TEMP_C, 188)
    s_tot = [calculate_solubility(float(t), "total") for t in temps]
    s_mono = [calculate_solubility(float(t), "monohydrate") for t in temps]
    s_alpha = [calculate_solubility(float(t), "alpha") for t in temps]
    s_beta = [calculate_solubility(float(t), "beta") for t in temps]

    exp_t = sorted(EXPERIMENTAL_SOLUBILITY_DATA.keys())
    exp_s = [EXPERIMENTAL_SOLUBILITY_DATA[t] for t in exp_t]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=temps,
            y=s_tot,
            mode="lines",
            name="S_tot (McLeod 2007, anhydre)",
            line=dict(color=NAVY, width=3.0),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=temps,
            y=s_mono,
            mode="lines",
            name="S_mono (éq. monohydraté)",
            line=dict(color=NAVY_MID, width=1.8, dash="dot"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=temps,
            y=s_beta,
            mode="lines",
            name="Anomère β dissous",
            line=dict(color=GOLD, width=2.0, dash="dash"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=temps,
            y=s_alpha,
            mode="lines",
            name="Anomère α dissous",
            line=dict(color=TEAL, width=2.0, dash="dash"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=exp_t,
            y=exp_s,
            mode="markers",
            name="Données exp. Whittier (1944) / Hudson (1908)",
            marker=dict(color=RUST, size=10, symbol="circle-open", line=dict(color=RUST, width=2.2)),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[final_temp_C],
            y=[final_sol],
            mode="markers+text",
            name="Point final actif",
            text=[f"  {final_temp_C:.1f} °C ({final_sol:.4f})"],
            textposition="top left",
            marker=dict(color="#34D399", size=12, symbol="diamond", line=dict(color="#F1F5F9", width=1.3)),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[DOCUMENT_REFERENCE_TEMPERATURE],
            y=[DOCUMENT_REFERENCE_SOLUBILITY],
            mode="markers",
            name=f"Réf. doc ({DOCUMENT_REFERENCE_TEMPERATURE:.0f} °C, {DOCUMENT_REFERENCE_SOLUBILITY:.2f})",
            marker=dict(color="#F43F5E", size=10, symbol="x"),
        )
    )

    apply_scientific_layout(
        fig,
        title="Solubilité du lactose (McLeod 2007), mutarotation (Roetman & Buma) & validation",
        xaxis_title="Température T (°C)",
        yaxis_title="Solubilité (kg lactose / kg eau libre)",
        height=460,
    )
    return fig


def _build_markdown_cheatsheet() -> str:
    """Génère un aide-mémoire Markdown/LaTeX exportable pour le rapport Sphinx ou PDF."""
    return f"""# Formulaire scientifique — LactoSim Studio (EC-2026-G15)

## 1. Bilans matière (kg/h)
- Conservation par composant : `sum(m_in,c) - sum(m_out,c) = 0` (`rel_tol = 1e-9`, `abs_tol = 1e-9 kg/h`)
- Fraction de matière sèche : `w_MS = (m_lac + m_prot + m_min) / m_tot`
- UF : `m_ret,prot = R_UF * m_alim,prot`, `m_perm,prot = (1 - R_UF) * m_alim,prot`
- OI (`target_dry_matter`) : `m_RO,tot = m_MS,UF / w_MS,OI`, `m_eau,RO = m_perm,eau - (m_RO,tot - m_MS,UF)`
- Évaporation : `m_conc,tot = m_MS,RO / w_MS,evap`, `m_vap = m_RO,eau - (m_conc,tot - m_MS,RO)`
- Séparation S/L (rétention `r`) : `m_gateau = m_cryst + r * m_liq_mere` ; `m_liq_evac = (1 - r) * m_liq_mere`

## 2. Thermodynamique (`Python/models/thermodynamics.py`)
- Antoine (NIST, 0–100 °C / 0.611–105 kPa) : `log10(P_mmHg) = {_ANTOINE_A} - {_ANTOINE_B} / ({_ANTOINE_C} + T)` ; `P_kPa = P_mmHg * 101.325 / 760`
- Chaleur latente IAPWS-IF97 (0–100 °C) : `h_fg(T) = {_HFG_C2} * T^2 + ({_HFG_C1}) * T + {_HFG_C0}` [kJ/kg]
- Capacités thermiques Choi & Okos (1986, 0–100 °C) :
  - Eau : `4.1762 - 9.0864e-5 * T + 5.4731e-6 * T^2`
  - Lactose : `1.5488 + 1.9625e-3 * T - 5.9399e-6 * T^2`
  - Protéines : `2.0082 + 1.2089e-3 * T - 1.3129e-6 * T^2`
  - Minéraux : `1.0926 + 1.8896e-3 * T - 3.6817e-6 * T^2`
- EPE idéale (`Kb = {WATER_EBULLIOSCOPIC_CONSTANT} K.kg/mol`) :
  - Lactose : `dTb_lac = Kb * (m_lac / {MOLAR_MASS_LACTOSE_ANHYDROUS_KG}) / m_eau`
  - Minéraux (indicatif, `M = 65 g/mol`, `i = 1.8`) : `dTb_min = Kb * (m_min / 0.065) * 1.8 / m_eau`
- Énergies : `P_prech = m_dot * Cp * (T_evap - T_alim) / 3600`, `P_vap = m_vap * h_fg(T_sat) / 3600`, `dH_cryst = {HEAT_OF_CRYSTALLIZATION_ALPHA_MONO} kJ/kg cristal`

## 3. Recompression Mécanique de Vapeur — MVR (`GUI/utils/mvr.py`)
- `T_cond = min(max(T_evap, T_sat + EPE_lac) + dT_pinch, 125.0)`
- `tau = P_sat(T_cond) / P_evap`
- `w_isen = (gamma / (gamma - 1)) * R_s * T_sat,K * (tau^((gamma - 1)/gamma) - 1)` (`gamma = {_GAMMA_STEAM}`, `R_s = {_R_STEAM_KJ_KG_K} kJ/(kg.K)`)
- `w_reel = w_isen / eta_is` ; `COP_MVR = Q_rec / W_comp`

## 4. Équilibre solide-liquide (`Python/models/sol_liq_eq.py`)
- McLeod (2007, 0–93.5 °C) : `S_tot(T) = {MCLEOD_A} * exp({MCLEOD_B} * T) / 100` [kg lac. anh. / kg eau libre]
- Roetman & Buma (1974) : `Km(T) = [beta]/[alpha] = {MUTAROTATION_A} - {MUTAROTATION_B} * T`
- Stœchiométrie α-lactose monohydraté : `alpha_w = {MOLAR_MASS_WATER}/{MOLAR_MASS_LACTOSE_ANHYDROUS} = {WATER_OF_CRYSTALLIZATION_RATIO:.6f}`
- Masse cristallisée (avec hydratation) : `m_cryst,anh = (m_lac,0 - S(T) * m_eau,0) / (1 - alpha_w * S(T))`
- Rendement : `Y = 100 * m_cryst,anh / m_lac,0`

## 5. Optimisation SLSQP (`GUI/utils/simulation.py`)
- Minimiser `J(x) = w_E * (E(x) / E_0) - w_Y * (Y(x) / Y_0)` sous `w_MS,evap - w_MS,OI >= 0.05`
"""


# ==========================================================================
# Chargement de la simulation active
# ==========================================================================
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
    eyebrow="Page 8 · Documentation scientifique & formulaire",
    title="Documentation, Équations & Modèles du Procédé",
    subtitle=(
        "Référentiel complet et traçable de toutes les équations, corrélations thermodynamiques, "
        "équilibres solide-liquide, algorithmes d'optimisation, hypothèses et références bibliographiques "
        "effectivement utilisés par LactoSim Studio."
    ),
)
render_telemetry_strip(sim, mvr_data)

# Bandeau KPI de couverture documentaire
k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    render_kpi_card("Modules modèles", "6", "py", "balances · thermo · sol_liq · solver · mc · scenarios", accent="navy")
with k2:
    render_kpi_card("Domaine eau/vapeur", "0–100", "°C", f"{MIN_VALID_PRESSURE_KPA}–{MAX_VALID_PRESSURE_KPA} kPa (Antoine NIST)", accent="gold")
with k3:
    render_kpi_card("Domaine α-monohydraté", f"0–{ALPHA_BETA_TRANSITION_TEMP_C:.1f}", "°C", "Transition α → β à 93,5 °C", accent="navy")
with k4:
    render_kpi_card("Tolérance bilans", "10⁻⁹", "kg/h", "Vérification globale & par composant", accent="success")
with k5:
    render_kpi_card("Sources vérifiées", "8", "réf.", "Littérature procédés laitiers & NIST/IF97", accent="gold")

st.markdown(
    """
    <div class="doc-callout">
        <b>Principe de source unique de vérité :</b> toutes les constantes, coefficients et courbes affichés sur cette page
        sont importés directement depuis <code>Python/models/</code> et <code>GUI/utils/mvr.py</code>.
        Aucune équation n'est dupliquée : toute modification du code scientifique se reflète automatiquement ici.
    </div>
    """,
    unsafe_allow_html=True,
)

# Exports rapides de la documentation
exp_c1, exp_c2, exp_c3 = st.columns([1.2, 1.2, 2.6])
with exp_c1:
    st.download_button(
        "Télécharger le formulaire (.md)",
        data=_build_markdown_cheatsheet().encode("utf-8"),
        file_name="formulaire_lactosim_ec2026_g15.md",
        mime="text/markdown",
        width="stretch",
        key="doc_dl_md",
    )
with exp_c2:
    const_export_df = pd.DataFrame(
        [
            ("M_lactose_anhydre", MOLAR_MASS_LACTOSE_ANHYDROUS, "g/mol", "sol_liq_eq.py"),
            ("M_H2O", MOLAR_MASS_WATER, "g/mol", "sol_liq_eq.py"),
            ("M_lactose_monohydrate", MOLAR_MASS_LACTOSE_MONOHYDRATE, "g/mol", "sol_liq_eq.py"),
            ("alpha_w (eau crist.)", WATER_OF_CRYSTALLIZATION_RATIO, "kg/kg", "sol_liq_eq.py"),
            ("MCLEOD_A", MCLEOD_A, "g/100 g eau", "sol_liq_eq.py"),
            ("MCLEOD_B", MCLEOD_B, "°C⁻¹", "sol_liq_eq.py"),
            ("MUTAROTATION_A", MUTAROTATION_A, "—", "sol_liq_eq.py"),
            ("MUTAROTATION_B", MUTAROTATION_B, "°C⁻¹", "sol_liq_eq.py"),
            ("ANTOINE_A", _ANTOINE_A, "log10(mmHg)", "thermodynamics.py"),
            ("ANTOINE_B", _ANTOINE_B, "°C", "thermodynamics.py"),
            ("ANTOINE_C", _ANTOINE_C, "°C", "thermodynamics.py"),
            ("HFG_C2", _HFG_C2, "kJ/(kg·°C²)", "thermodynamics.py"),
            ("HFG_C1", _HFG_C1, "kJ/(kg·°C)", "thermodynamics.py"),
            ("HFG_C0", _HFG_C0, "kJ/kg", "thermodynamics.py"),
            ("Kb_eau", WATER_EBULLIOSCOPIC_CONSTANT, "K·kg/mol", "thermodynamics.py"),
            ("dH_cryst_alpha_mono", HEAT_OF_CRYSTALLIZATION_ALPHA_MONO, "kJ/kg cristal", "thermodynamics.py"),
            ("gamma_vapeur_MVR", _GAMMA_STEAM, "—", "GUI/utils/mvr.py"),
            ("R_vapeur_MVR", _R_STEAM_KJ_KG_K, "kJ/(kg·K)", "GUI/utils/mvr.py"),
        ],
        columns=["Constante", "Valeur", "Unité", "Module source"],
    )
    st.download_button(
        "Exporter les constantes (.csv)",
        data=to_csv_bytes(const_export_df),
        file_name="constantes_lactosim_ec2026_g15.csv",
        mime="text/csv",
        width="stretch",
        key="doc_dl_csv",
    )

# ==========================================================================
# Onglets principaux
# ==========================================================================
tab_arch, tab_bal, tab_thermo, tab_cryst, tab_opt, tab_lim = st.tabs([
    "1. Architecture & Données",
    "2. Bilans Matière",
    "3. Thermodynamique & MVR",
    "4. Solubilité & Cristallisation",
    "5. SLSQP & Multicritère",
    "6. Hypothèses & Références",
])

# --------------------------------------------------------------------------
# ONGLET 1 — Vue d'ensemble, Architecture & Constantes
# --------------------------------------------------------------------------
with tab_arch:
    st.markdown("### Contexte du projet & chaîne logicielle")
    c_a1, c_a2 = st.columns([1.15, 1.0], gap="medium")
    with c_a1:
        st.markdown(
            """
            <div class="sci-card">
                <div class="sci-card-title"><span>Projet EC-2026-G15 — LactoSim Studio</span><span class="status-pill status-gold">Streamlit + Python</span></div>
                <p class="sci-muted">
                    <b>Sujet :</b> Valorisation du lactosérum en lactose cristallisé (α-lactose monohydraté) —
                    optimisation de la concentration sous vide et de la cristallisation contrôlée.<br/>
                    <b>Étudiantes :</b> Karima Elrahabi · Morjan Fatima Zahra<br/>
                    <b>Encadrement :</b> HAFSAMESSAOUDI<br/>
                    <b>Chaîne de calcul :</b> <code>Python/models/</code> (moteur physique sans dépendance UI)
                    → <code>GUI/utils/simulation.py</code> (passerelle & cache Streamlit + SLSQP)
                    → <code>GUI/pages/1..8</code> (interface interactive temps réel).
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c_a2:
        st.markdown(
            """
            <div class="sci-card">
                <div class="sci-card-title"><span>Distinction paramètres imposés / grandeurs calculées</span><span class="status-pill status-ok">Traçabilité</span></div>
                <p class="sci-muted">
                    • <b>Imposés par l'utilisateur :</b> débit et composition du lactosérum, rétention UF,
                    mode &amp; cible OI, MS cible évaporateur, <i>T</i> et <i>P</i> d'évaporation,
                    paliers de cristallisation, rétention gâteau, options physiques (hydratation, Cp(T), séchage).<br/>
                    • <b>Calculés par les modèles :</b> tous les courants intermédiaires et finaux,
                    <i>T</i><sub>sat</sub>, <i>h<sub>fg</sub></i>, <i>C<sub>p</sub></i>, EPE, puissances thermiques,
                    performance MVR, solubilité, sursaturation, rendement, pureté et fermeture des bilans.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### Cartographie des modules de calcul")
    modules_df = pd.DataFrame(
        [
            ("Python/models/balances.py", "Stream, check_mass_balance", "Conservation massique globale & par composant (eau, lactose, protéines, minéraux)", "kg/h · tol. 10⁻⁹"),
            ("Python/models/thermodynamics.py", "Antoine, IAPWS-IF97, Choi & Okos, EPE, Q_sens, h_cryst", "Propriétés vapeur d'eau, Cp(T), élévation ébullioscopique et puissances thermiques", "0–100 °C · 0,611–105 kPa"),
            ("Python/models/sol_liq_eq.py", "McLeod, Roetman & Buma, crist. multi-paliers, séparation S/L", "Équilibre solide-liquide, mutarotation, hydratation α-monohydraté et séchage conceptuel", "0–93,5 °C"),
            ("Python/models/solver.py", "simulate_process", "Couplage séquentiel des 7 opérations unitaires + contrôle automatique des bilans", "Régime stationnaire"),
            ("Python/models/multicriteria.py", "build_process_configurations, evaluate_multicriteria", "Évaluation pondérée /100 des filières A, B, C et E (configuration active)", "4 critères normalisés"),
            ("Python/models/scenarios.py", "DEFAULT_PARAMETERS, validate_parameters", "Validation stricte des types, finitude, sommes et bornes physiques", "Schéma 19 paramètres"),
            ("GUI/utils/mvr.py", "compute_mvr_performance", "Compression isentropique/réelle de la vapeur et bilan énergétique MVR", "γ = 1,32 · T_cond ≤ 125 °C"),
            ("GUI/utils/simulation.py", "optimize_process_slsqp, run_simulation", "Mise en cache Streamlit et optimisation sous contraintes SciPy SLSQP", "4 variables, 1 contrainte"),
        ],
        columns=["Fichier", "Fonctions principales", "Rôle scientifique", "Domaine / Précision"],
    )
    st.dataframe(modules_df, width="stretch", hide_index=True)

    st.markdown("### Paramètres nominaux par défaut & constantes physiques")
    c_p1, c_p2 = st.columns([1.15, 1.0], gap="medium")
    with c_p1:
        comp_def = DEFAULT_PARAMETERS["feed_composition"]
        defaults_df = pd.DataFrame(
            [
                ("Débit d'alimentation", f"{DEFAULT_PARAMETERS['feed_flow']:.1f}", "kg/h", "> 0"),
                ("Composition (eau / lac / prot / min)", f"{comp_def['eau']*100:.1f} / {comp_def['lactose']*100:.1f} / {comp_def['proteines']*100:.1f} / {comp_def['mineraux']*100:.1f}", "% massique", "Somme = 100 %"),
                ("T / P d'alimentation", f"{DEFAULT_PARAMETERS['feed_temperature']:.1f} °C / {DEFAULT_PARAMETERS['feed_pressure']:.3f} kPa", "°C / kPa", "0–100 °C ; ≤ 1013,25 kPa"),
                ("Rétention protéines UF", f"{DEFAULT_PARAMETERS['uf_protein_retention']*100:.1f}", "%", "0–100 %"),
                ("OI — MS cible (active)", f"{DEFAULT_PARAMETERS['ro_dry_matter']*100:.1f}", "% MS", "w_UF < w_OI < 100 %"),
                ("Évap. — MS cible", f"{DEFAULT_PARAMETERS['evap_dry_matter']*100:.1f}", "% MS", "w_OI < w_evap < 100 %"),
                ("Évap. — T / P", f"{DEFAULT_PARAMETERS['evap_temperature']:.1f} °C / {DEFAULT_PARAMETERS['evap_pressure']:.1f} kPa", "°C / kPa", "0–100 °C ; 0,611–105 kPa"),
                ("Paliers de cristallisation", " → ".join(f"{t:.0f}" for t in DEFAULT_PARAMETERS["crystallization_temperatures"]), "°C", "Décroissants, 0–93,5 °C"),
                ("Rétention liqueur mère gâteau", f"{DEFAULT_PARAMETERS['cake_water_retention']*100:.1f}", "%", "0–100 %"),
                ("Temps / agitation (informatifs)", f"{DEFAULT_PARAMETERS['crystallization_time']:.1f} h / {DEFAULT_PARAMETERS['agitation_speed']:.0f} rpm", "h / rpm", "> 0 (non cinétique)"),
            ],
            columns=["Paramètre", "Valeur nominale", "Unité", "Plage valide"],
        )
        st.dataframe(defaults_df, width="stretch", hide_index=True)
    with c_p2:
        st.dataframe(const_export_df, width="stretch", hide_index=True)

    st.markdown("### Guide des pages de LactoSim Studio")
    pages_df = pd.DataFrame(
        [
            ("app.py", "Accueil", "KPI temps réel, PFD interactif, jumeau 3D, Sankey, profils et matrice multicritère"),
            ("1_Dashboard.py", "Dashboard", "Contexte, indicateurs clés, comparaison aux références document et bilans"),
            ("2_Process_Flow.py", "Process Flow", "Inspection détaillée des 7 opérations unitaires et schémas P&ID"),
            ("3_Evaporation.py", "Évaporation", "Simulateur évaporation sous vide + boucle MVR (Antoine, IF97, EPE, Cp)"),
            ("4_Crystallization.py", "Cristallisation", "Équilibre solide-liquide McLeod, sursaturation et profils multi-paliers"),
            ("5_Digital_Twin.py", "Jumeau Numérique", "Pilotage global couplé avec alertes de cohérence physique"),
            ("6_Optimization.py", "Optimisation SLSQP", "Minimisation pondérée rendement/énergie sous contraintes"),
            ("7_Scenarios.py", "Scénarios", "Création, duplication et comparaison multi-scénarios avec export CSV/Excel"),
            ("8_Documentation.py", "Documentation & Équations", "Formulaire scientifique complet, validation et bibliographie (cette page)"),
        ],
        columns=["Fichier", "Page", "Contenu"],
    )
    st.dataframe(pages_df, width="stretch", hide_index=True)

# --------------------------------------------------------------------------
# ONGLET 2 — Bilans Matière & Opérations Unitaires
# --------------------------------------------------------------------------
with tab_bal:
    st.markdown("### Équations de conservation et modèles des 7 opérations unitaires")
    st.caption(
        f"Composants suivis : {', '.join(COMPONENTS)} | "
        f"Matière sèche (MS) : {', '.join(DRY_MATTER_COMPONENTS)}. Unités : kg/h et fractions massiques (—)."
    )

    _eq_card(
        "1. Conservation stationnaire & critère de fermeture des bilans",
        [("balances.py", ""), ("tol. 10⁻⁹ kg/h", "teal")],
        "Pour chaque volume de contrôle (unitaire ou enveloppe globale) et pour chaque composant <i>c</i>, "
        "le solveur vérifie la conservation stricte via <code>math.isclose(..., rel_tol=1e-9, abs_tol=1e-9)</code>.",
        latex_expr=(
            r"\sum_{i \in \text{entrées}} \dot{m}_{i,c} - \sum_{j \in \text{sorties}} \dot{m}_{j,c} = 0"
            r"\qquad \forall c \in \{\text{eau}, \text{lactose}, \text{protéines}, \text{minéraux}\}"
        ),
        note=(
            "<b>Fraction de matière sèche :</b> "
            "<code>w_MS = (m_lac + m_prot + m_min) / m_tot</code> · "
            "<b>Erreur relative :</b> <code>|Δm| / m_entrée × 100 %</code>."
        ),
        accent="teal",
    )

    _eq_card(
        "2. Alimentation & Ultrafiltration (UF)",
        [("solver.py", ""), ("Rétention sélective", "gold")],
        "Le lactosérum brut est scindé en un rétentat protéique (WPC) et un perméat d'ultrafiltration. "
        "L'eau, le lactose et les minéraux traversent intégralement la membrane ; seule la fraction protéique "
        "<code>R_UF</code> est retenue.",
        latex_expr=(
            r"\dot{m}_{\text{alim},c} = w_{\text{alim},c}\,\dot{m}_{\text{alim}}"
            r"\qquad ; \qquad"
            r"\dot{m}_{\text{rét,prot}} = R_{\text{UF}}\,\dot{m}_{\text{alim,prot}}"
            r"\qquad ; \qquad"
            r"\dot{m}_{\text{perm,prot}} = (1 - R_{\text{UF}})\,\dot{m}_{\text{alim,prot}}"
        ),
        note=(
            f"<b>Application active :</b> alimentation = <b>{fmt_num(streams['whey'].total_flow, 1)} kg/h</b> "
            f"(MS {fmt_num(streams['whey'].dry_matter_fraction * 100, 2)} %) ; "
            f"R_UF = <b>{params['uf_protein_retention']*100:.1f} %</b> → rétentat WPC = "
            f"<b>{fmt_num(streams['retentate_uf'].total_flow, 2)} kg/h</b>."
        ),
        accent="gold",
    )

    _eq_card(
        "3. Osmose Inverse (OI — pré-concentration membranaire)",
        [("solver.py", ""), ("2 modes", "")],
        "L'OI retire de l'eau pure du perméat UF en conservant 100 % des solutés. "
        "Deux modes de spécification sont implémentés : cible en matière sèche (<code>target_dry_matter</code>) "
        "ou fraction d'eau retirée (<code>water_removal</code>).",
        latex_expr=(
            r"\text{Mode MS cible :}\quad"
            r"\dot{m}_{\text{eau,RO}} = \dot{m}_{\text{perm,eau}} - "
            r"\left(\frac{\dot{m}_{\text{MS,UF}}}{w_{\text{MS,RO}}^{\text{cible}}} - \dot{m}_{\text{MS,UF}}\right)"
            r"\qquad ; \qquad"
            r"\text{Mode fraction :}\quad"
            r"\dot{m}_{\text{eau,RO}} = f_{\text{RO}}\,\dot{m}_{\text{perm,eau}}"
        ),
        note=(
            f"<b>Application active :</b> OI = <b>{'Active' if params['ro_enabled'] else 'Bypass'}</b> · "
            f"eau extraite = <b>{fmt_num(res['ro_water_removed_kg_h'], 2)} kg/h</b> "
            f"({fmt_num(res['ro_water_removal_percent'], 1)} % de l'eau UF) · "
            f"MS sortie OI = <b>{fmt_num(res['ro_dry_matter_percent'], 2)} %</b>."
        ),
    )

    _eq_card(
        "4. Évaporation sous vide (bilan matière à MS cible)",
        [("solver.py", ""), ("Concentrat", "gold")],
        "L'eau vaporisée est supposée pure (aucun entraînement de solutés) afin d'atteindre la fraction "
        "de matière sèche cible <code>w_MS,evap</code> en sortie d'évaporateur.",
        latex_expr=(
            r"\dot{m}_{\text{conc,tot}} = \frac{\dot{m}_{\text{MS,RO}}}{w_{\text{MS,evap}}^{\text{cible}}}"
            r"\qquad ; \qquad"
            r"\dot{m}_{\text{vap}} = \dot{m}_{\text{RO,eau}} - \left(\dot{m}_{\text{conc,tot}} - \dot{m}_{\text{MS,RO}}\right)"
        ),
        note=(
            f"<b>Application active :</b> eau évaporée = <b>{fmt_num(res['evaporated_water_kg_h'], 2)} kg/h</b> · "
            f"concentrat = <b>{fmt_num(streams['concentrate'].total_flow, 2)} kg/h</b> "
            f"(MS <b>{fmt_num(res['concentrate_dry_matter_percent'], 2)} %</b>)."
        ),
        accent="gold",
    )

    _eq_card(
        "5. Séparation solide-liquide (centrifugation / filtration)",
        [("sol_liq_eq.py", ""), ("Rétention r", "teal")],
        "Les cristaux formés (et leur eau de cristallisation) passent intégralement dans le gâteau humide. "
        "Une fraction massique <i>r</i> de la liqueur mère résiduelle (eau libre, lactose dissous, protéines, minéraux) "
        "est entraînée dans le gâteau ; le complément (1 − <i>r</i>) constitue la liqueur mère évacuée.",
        latex_expr=(
            r"\begin{aligned}"
            r"\dot{m}_{\text{gâteau,eau}} &= \dot{m}_{\text{eau,crist}} + r\,\dot{m}_{\text{eau,libre}} & "
            r"\dot{m}_{\text{LM,eau}} &= (1 - r)\,\dot{m}_{\text{eau,libre}} \\"
            r"\dot{m}_{\text{gâteau,lac}} &= \dot{m}_{\text{crist,anh}} + r\,\dot{m}_{\text{lac,diss}} & "
            r"\dot{m}_{\text{LM,lac}} &= (1 - r)\,\dot{m}_{\text{lac,diss}} \\"
            r"\dot{m}_{\text{gâteau,imp}} &= r\,\dot{m}_{\text{imp}} & "
            r"\dot{m}_{\text{LM,imp}} &= (1 - r)\,\dot{m}_{\text{imp}}"
            r"\end{aligned}"
        ),
        note=(
            f"<b>Application active :</b> r = <b>{params['cake_water_retention']*100:.1f} %</b> · "
            f"gâteau humide = <b>{fmt_num(res['cake_flow_kg_h'], 2)} kg/h</b> · "
            f"liqueur mère = <b>{fmt_num(res['mother_liquor_kg_h'], 2)} kg/h</b> · "
            f"humidité libre gâteau = <b>{fmt_num(res['wet_cake_moisture_percent'], 2)} %</b>."
        ),
        accent="teal",
    )

    _eq_card(
        "6. Séchage conceptuel du gâteau humide",
        [("sol_liq_eq.py", ""), ("Eau libre uniquement", "")],
        "Le séchage élimine uniquement l'eau libre entraînée dans le gâteau humide. "
        "L'eau de cristallisation liée au réseau de l'α-lactose monohydraté est conservée dans le produit sec.",
        latex_expr=(
            r"\dot{m}_{\text{vap,séch}} = r\,\dot{m}_{\text{eau,libre}}"
            r"\qquad ; \qquad"
            r"\dot{m}_{\text{sec,eau}} = \dot{m}_{\text{eau,crist}}"
            r"\qquad ; \qquad"
            r"\dot{m}_{\text{sec,tot}} = \dot{m}_{\text{gâteau,tot}} - \dot{m}_{\text{vap,séch}}"
        ),
        note=(
            f"<b>Application active :</b> vapeur sécheur = <b>{fmt_num(streams['dryer_vapor'].total_flow, 2)} kg/h</b> · "
            f"produit sec = <b>{fmt_num(res['dry_product_kg_h'], 2)} kg/h</b> "
            f"(pureté cristaux α-mono = <b>{fmt_num(res['crystal_purity_dry_percent'], 2)} %</b> ; "
            f"pureté lactose total sec = <b>{fmt_num(res['lactose_purity_dry_percent'], 2)} %</b>)."
        ),
    )

    st.markdown("#### Récapitulatif numérique des bilans de la simulation active")
    bal_rows = []
    for name, b in sim["balances"].items():
        bal_rows.append(
            {
                "Volume de contrôle": name.replace("_", " ").capitalize(),
                "Entrée (kg/h)": round(b["inlet_kg_h"], 4),
                "Sortie (kg/h)": round(b["outlet_kg_h"], 4),
                "Erreur (kg/h)": f"{b['error_kg_h']:.3e}",
                "Erreur rel. (%)": f"{b['relative_error_percent']:.3e}",
                "Statut": "OK" if b["is_balanced"] else "Écart",
            }
        )
    st.dataframe(pd.DataFrame(bal_rows), width="stretch", hide_index=True)

# --------------------------------------------------------------------------
# ONGLET 3 — Thermodynamique, Évaporation & MVR
# --------------------------------------------------------------------------
with tab_thermo:
    st.markdown("### Corrélations thermodynamiques eau / vapeur & mélanges laitiers")

    _eq_card(
        "1. Équation d'Antoine (NIST) — Pression et température de saturation",
        [("thermodynamics.py", ""), ("0–100 °C", "gold"), ("0,611–105 kPa", "")],
        "Relie la pression de vapeur saturante de l'eau pure à la température. "
        "Utilisée sous forme directe <i>P</i><sub>sat</sub>(<i>T</i>) (notamment pour le condenseur MVR) "
        "et inversée <i>T</i><sub>sat</sub>(<i>P</i>) pour calculer la température d'ébullition sous vide.",
        latex_expr=(
            r"\log_{10}\!\left(P_{\text{mmHg}}\right) = A - \frac{B}{C + T}"
            r"\qquad \Longleftrightarrow \qquad"
            r"T_{\text{sat}}(P) = \frac{B}{A - \log_{10}\!\left(P_{\text{mmHg}}\right)} - C"
            r"\qquad \text{avec } P_{\text{kPa}} = P_{\text{mmHg}} \cdot \frac{101{,}325}{760}"
        ),
        note=(
            f"<b>Constantes NIST (eau liquide) :</b> "
            f"<code>A = {_ANTOINE_A}</code> · <code>B = {_ANTOINE_B}</code> · <code>C = {_ANTOINE_C}</code>. "
            f"<b>Point actif :</b> à <b>{params['evap_pressure']:.1f} kPa</b>, "
            f"<code>T_sat = {res['water_saturation_temp_C']:.2f} °C</code>."
        ),
        accent="gold",
    )

    _eq_card(
        "2. Chaleur latente de vaporisation h_fg(T) — Ajustement IAPWS-IF97",
        [("thermodynamics.py", ""), ("0–100 °C", "teal"), ("err. max < 0,5 kJ/kg", "")],
        "Polynôme quadratique ajusté sur les tables vapeur <b>IAPWS-IF97</b> entre 0 et 100 °C. "
        "Dans l'évaporateur, <i>h<sub>fg</sub></i> est évaluée dynamiquement à <i>T</i><sub>sat</sub>(<i>P</i><sub>évap</sub>).",
        latex_expr=(
            r"h_{fg}(T) = c_2\,T^2 + c_1\,T + c_0 \quad [\text{kJ/kg}]"
        ),
        note=(
            f"<b>Coefficients :</b> <code>c₂ = {_HFG_C2:.8e}</code> · <code>c₁ = {_HFG_C1:.8f}</code> · "
            f"<code>c₀ = {_HFG_C0:.5f}</code> (référence à 30 kPa : <code>{LATENT_HEAT_WATER} kJ/kg</code>). "
            f"<b>Point actif :</b> <code>h_fg({res['water_saturation_temp_C']:.2f} °C) = {res['latent_heat_kJ_kg']:.2f} kJ/kg</code>."
        ),
        accent="teal",
    )

    t_cp_mid = 0.5 * (params["feed_temperature"] + params["evap_temperature"])
    render_chart_with_download(
        _build_vapor_curve_fig(
            res["water_saturation_temp_C"],
            params["evap_pressure"],
            res["latent_heat_kJ_kg"],
        ),
        filename="doc_antoine_iapws_if97",
        key="doc_vapor_fig",
    )

    _eq_card(
        "3. Capacités thermiques massiques Cp(T) — Choi & Okos (1986)",
        [("thermodynamics.py", ""), ("0–100 °C", ""), ("Additivité massique", "gold")],
        "Capacités thermiques des matrices alimentaires aqueuses en fonction de la température (°C), "
        "pondérées par les fractions massiques du courant à la température moyenne de transfert.",
        latex_expr=(
            r"C_{p,i}(T) = a_{0,i} + a_{1,i}\,T + a_{2,i}\,T^2"
            r"\qquad ; \qquad"
            r"C_{p,\text{mélange}}(T) = \frac{\sum_i w_i\,C_{p,i}(T)}{\sum_i w_i}"
        ),
        note=(
            f"<b>Option active :</b> <code>use_temp_dependent_cp = {params['use_temp_dependent_cp']}</code> · "
            f"à <i>T</i><sub>moy</sub> = <b>{t_cp_mid:.1f} °C</b>, "
            f"<code>Cp_mélange = {res['evap_feed_cp_kJ_kgK']:.4f} kJ/(kg·K)</code>."
        ),
    )

    cp_table = pd.DataFrame(
        [
            ("Eau", "4,1762", "−9,0864 × 10⁻⁵", "+5,4731 × 10⁻⁶", f"{CP_WATER:.2f}", round(calculate_component_cp("eau", t_cp_mid), 4)),
            ("Lactose (glucide)", "1,5488", "+1,9625 × 10⁻³", "−5,9399 × 10⁻⁶", f"{CP_LACTOSE:.2f} (sol.) / {CP_LACTOSE_DISSOLVED_REF:.2f} (liq.)", round(calculate_component_cp("lactose", t_cp_mid), 4)),
            ("Protéines", "2,0082", "+1,2089 × 10⁻³", "−1,3129 × 10⁻⁶", f"{CP_PROTEIN:.2f}", round(calculate_component_cp("proteines", t_cp_mid), 4)),
            ("Minéraux (cendres)", "1,0926", "+1,8896 × 10⁻³", "−3,6817 × 10⁻⁶", f"{CP_MINERALS:.2f}", round(calculate_component_cp("mineraux", t_cp_mid), 4)),
        ],
        columns=["Composant", "a₀", "a₁ (×T)", "a₂ (×T²)", "Cp const. réf. (kJ/(kg·K))", f"Cp actif à {t_cp_mid:.1f} °C"],
    )
    st.dataframe(cp_table, width="stretch", hide_index=True)

    render_chart_with_download(
        _build_cp_curve_fig(t_cp_mid),
        filename="doc_cp_choi_okos",
        key="doc_cp_fig",
    )

    _eq_card(
        "4. Élévation du point d'ébullition (EPE / BPE)",
        [("thermodynamics.py", ""), ("Loi ébullioscopique idéale", "amber")],
        "L'élévation du point d'ébullition est décomposée entre la contribution idéale du lactose "
        "(non-électrolyte, <i>i</i> = 1) et une estimation indicative de la fraction minérale.",
        latex_expr=(
            r"\Delta T_{b,\text{lac}} = K_b\,\frac{m_{\text{lac}} / M_{\text{lac}}}{m_{\text{eau}}}"
            r"\qquad ; \qquad"
            r"\Delta T_{b,\text{min}}^{\text{est}} = K_b\,\frac{(m_{\text{min}} / M_{\text{min}})\cdot i_{\text{min}}}{m_{\text{eau}}}"
            r"\qquad ; \qquad"
            r"T_{\text{éb,eff}} = T_{\text{sat}}(P) + \Delta T_{b,\text{lac}}"
        ),
        note=(
            f"<b>Paramètres :</b> <code>Kb = {WATER_EBULLIOSCOPIC_CONSTANT} K·kg/mol</code>, "
            f"<code>M_lac = {MOLAR_MASS_LACTOSE_ANHYDROUS_KG} kg/mol</code>, "
            f"<code>M_min = 0,065 kg/mol</code>, <code>i_min = 1,8</code> (indicatif). "
            f"<b>Point actif :</b> EPE lactose = <b>+{res['boiling_point_elevation_lactose_C']:.2f} °C</b> · "
            f"EPE minéraux (est.) = <b>+{res['boiling_point_elevation_minerals_est_C']:.2f} °C</b>."
        ),
        accent="amber",
    )

    _eq_card(
        "5. Puissances thermiques (évaporation, refroidissement, cristallisation)",
        [("thermodynamics.py", ""), ("kW", "gold")],
        "Conversion horaire des débits (kg/h → kg/s) par division par 3600. "
        "Convention thermodynamique : <i>Q</i> &gt; 0 pour un apport de chaleur, <i>Q</i> &lt; 0 pour un retrait / exothermie.",
        latex_expr=(
            r"P_{\text{préch}} = \frac{\dot{m}_{\text{RO}}\,C_{p}\,(T_{\text{évap}} - T_{\text{alim}})}{3600}"
            r"\quad ;\quad"
            r"P_{\text{vap}} = \frac{\dot{m}_{\text{vap}}\,h_{fg}(T_{\text{sat}})}{3600}"
            r"\quad ;\quad"
            r"P_{\text{tot}} = P_{\text{préch}} + P_{\text{vap}}"
        ),
        note=(
            f"<b>Refroidissement sensible :</b> <code>P_refr = m_conc · Cp_conc · (T_fin − T_évap) / 3600 = "
            f"{fmt_num(res['cooling_energy_kW'], 2)} kW</code> · "
            f"<b>Chaleur de cristallisation :</b> <code>ΔH_cryst = {HEAT_OF_CRYSTALLIZATION_ALPHA_MONO} kJ/kg cristal</code> "
            f"→ <code>P_cryst = {fmt_num(res['crystallization_heat_kW'], 3)} kW</code> (exothermique)."
        ),
        accent="gold",
    )

    _eq_card(
        "6. Recompression Mécanique de Vapeur — Boucle MVR",
        [("GUI/utils/mvr.py", ""), ("Gaz parfait polytropique", "teal")],
        "La vapeur issue de l'évaporateur à (<i>P</i><sub>évap</sub>, <i>T</i><sub>sat</sub>) est comprimée "
        "jusqu'à <i>P</i><sub>cond</sub> = <i>P</i><sub>sat</sub>(<i>T</i><sub>cond</sub>) pour recycler sa chaleur "
        "latente dans la calandre. L'ébullition effective inclut l'EPE du lactose et le pincement Δ<i>T</i><sub>pinch</sub>.",
        latex_expr=(
            r"\begin{aligned}"
            r"T_{\text{cond}} &= \min\!\left(\max(T_{\text{évap}}, T_{\text{sat}} + \Delta T_{b,\text{lac}}) + \Delta T_{\text{pinch}},\, 125\right)"
            r"\qquad ; \qquad \tau = \frac{P_{\text{sat}}(T_{\text{cond}})}{P_{\text{évap}}} \\"
            r"w_{\text{isen}} &= \frac{\gamma}{\gamma - 1}\,R_s\,T_{\text{sat,K}}\left(\tau^{\frac{\gamma-1}{\gamma}} - 1\right)"
            r"\qquad ; \qquad W_{\text{comp}} = \frac{\dot{m}_{\text{vap}}}{3600}\cdot\frac{w_{\text{isen}}}{\eta_{\text{is}}} \\"
            r"T_{\text{surch}} &= T_{\text{sat,K}}\left(1 + \frac{\tau^{\frac{\gamma-1}{\gamma}} - 1}{\eta_{\text{is}}}\right) - 273{,}15"
            r"\qquad ; \qquad \text{COP}_{\text{MVR}} = \frac{Q_{\text{réc}}}{W_{\text{comp}}}"
            r"\end{aligned}"
        ),
        note=(
            f"<b>Constantes vapeur :</b> <code>γ = {_GAMMA_STEAM}</code>, "
            f"<code>R_s = R / M_H2O = {_R_STEAM_KJ_KG_K} kJ/(kg·K)</code>. "
            f"<b>Plancher d'appoint thermique :</b> <code>max(P_tot − Q_réc, 0,35 × P_préch)</code>. "
            f"<b>Actif :</b> τ = <b>{mvr_data['compression_ratio']:.2f}</b> · "
            f"W_comp = <b>{fmt_num(mvr_data['compressor_power_kW'], 2)} kW</b> · "
            f"COP = <b>{fmt_num(mvr_data['cop_mvr'], 1)}</b> · "
            f"économie = <b>{fmt_num(mvr_data['energy_savings_pct'], 1)} %</b>."
        ),
        accent="teal",
    )

# --------------------------------------------------------------------------
# ONGLET 4 — Équilibre Solide-Liquide & Cristallisation
# --------------------------------------------------------------------------
with tab_cryst:
    st.markdown("### Équilibres thermodynamiques du lactose dans l'eau")

    _eq_card(
        "1. Solubilité totale à l'équilibre — McLeod (2007)",
        [("sol_liq_eq.py", ""), ("0–93,5 °C", "gold"), ("α-monohydraté", "")],
        "Solubilité d'équilibre du lactose total dissous (α + β à l'équilibre de mutarotation) dans l'eau pure, "
        "ajustée sur les données classiques de Hudson (1908) et Whittier (1944).",
        latex_expr=(
            r"S_{\text{tot}}(T) = \frac{10{,}9109 \cdot \exp(0{,}02804 \cdot T)}{100}"
            r"\quad \left[\frac{\text{kg lactose anhydre}}{\text{kg eau libre}}\right]"
        ),
        note=(
            f"<b>Transition polymorphique :</b> <code>T &lt; {ALPHA_BETA_TRANSITION_TEMP_C:.1f} °C</code> → α-lactose monohydraté "
            f"(<code>C₁₂H₂₂O₁₁·H₂O</code>, M = {MOLAR_MASS_LACTOSE_MONOHYDRATE:.3f} g/mol) ; "
            f"<code>T ≥ {ALPHA_BETA_TRANSITION_TEMP_C:.1f} °C</code> → β-lactose anhydre (hors domaine McLeod). "
            f"<b>Point final actif ({res['final_temperature_C']:.1f} °C) :</b> "
            f"<code>S_tot = {res['solubility_kg_kg']:.4f} kg/kg</code>."
        ),
        accent="gold",
    )

    _eq_card(
        "2. Équilibre de mutarotation α ⇌ β — Roetman & Buma (1974)",
        [("sol_liq_eq.py", ""), ("Visser, 1982", "")],
        "Répartition thermodynamique entre les deux anomères dissous α et β. "
        "Seul l'anomère α cristallise sous forme monohydratée ; le modèle suppose la mutarotation à l'équilibre.",
        latex_expr=(
            r"K_m(T) = \frac{[\beta]}{[\alpha]} = 1{,}64 - 0{,}0027 \cdot T"
            r"\qquad ; \qquad"
            r"S_\alpha(T) = \frac{S_{\text{tot}}(T)}{1 + K_m(T)}"
            r"\qquad ; \qquad"
            r"S_\beta(T) = \frac{K_m(T)\,S_{\text{tot}}(T)}{1 + K_m(T)}"
        ),
        note=(
            f"<b>À T finale ({res['final_temperature_C']:.1f} °C) :</b> "
            f"<code>K_m = {calculate_mutarotation_ratio(res['final_temperature_C']):.4f}</code> · "
            f"<code>S_α = {calculate_solubility(res['final_temperature_C'], 'alpha'):.4f}</code> · "
            f"<code>S_β = {calculate_solubility(res['final_temperature_C'], 'beta'):.4f}</code> kg/kg eau."
        ),
    )

    _eq_card(
        "3. Rapports de saturation et sursaturations",
        [("sol_liq_eq.py", ""), ("Force motrice", "teal")],
        "Quantifie l'écart à l'équilibre thermodynamique avant cristallisation pour une concentration initiale "
        "<i>C</i><sub>0</sub> = <i>m</i><sub>lac,0</sub> / <i>m</i><sub>eau,0</sub>.",
        latex_expr=(
            r"S_r = \frac{C_0}{S_{\text{tot}}(T)}"
            r"\qquad ; \qquad"
            r"\sigma = S_r - 1 = \frac{C_0 - S_{\text{tot}}(T)}{S_{\text{tot}}(T)}"
            r"\qquad ; \qquad"
            r"\Delta C = C_0 - S_{\text{tot}}(T)"
        ),
        note=(
            "<b>Classification :</b> <code>S_r &lt; 1</code> sous-saturée · <code>S_r = 1</code> saturée "
            "(tol. 10⁻⁹) · <code>S_r &gt; 1</code> sursaturée (cristallisation possible)."
        ),
        accent="teal",
    )

    _eq_card(
        "4. Cristallisation stœchiométrique en α-lactose monohydraté",
        [("sol_liq_eq.py", ""), ("Hydratation prise en compte", "gold")],
        "Chaque mole de lactose anhydre qui cristallise fixe 1 mole d'eau dans le réseau cristallin, "
        "ce qui réduit l'eau libre disponible et augmente légèrement la quantité de cristaux formés. "
        "La forme analytique exacte est obtenue en résolvant l'équilibre couplé :",
        latex_expr=(
            r"\begin{aligned}"
            r"\alpha_w &= \frac{M_{\text{H}_2\text{O}}}{M_{\text{lac,anh}}} = \frac{18{,}015}{342{,}30} \approx 0{,}052629"
            r"\qquad ; \qquad m_{\text{eau,crist}} = \alpha_w\,m_{\text{crist,anh}} \\"
            r"m_{\text{lac,diss}} &= S(T)\,\left(m_{\text{eau},0} - \alpha_w\,m_{\text{crist,anh}}\right)"
            r"\;\Longrightarrow\; m_{\text{crist,anh}} = \frac{m_{\text{lac},0} - S(T)\,m_{\text{eau},0}}{1 - \alpha_w\,S(T)} \\"
            r"m_{\text{crist,mono}} &= m_{\text{crist,anh}}\,(1 + \alpha_w) = m_{\text{crist,anh}} + m_{\text{eau,crist}}"
            r"\end{aligned}"
        ),
        note=(
            f"<b>Sans hydratation (<code>account_for_hydration=False</code>) :</b> "
            f"<code>m_crist = m_lac,0 − S(T)·m_eau,0</code>. "
            f"<b>Facteur monohydraté :</b> <code>1 + α_w = {MONOHYDRATE_TO_ANHYDROUS_RATIO:.6f}</code>. "
            f"<b>Multi-paliers :</b> le calcul est appliqué séquentiellement à la liqueur restante à chaque palier décroissant "
            f"({' → '.join(f'{t:.1f}' for t in params['crystallization_temperatures'])} °C)."
        ),
        accent="gold",
    )

    _eq_card(
        "5. Indicateurs de rendement et de pureté",
        [("sol_liq_eq.py", ""), ("%", "")],
        "Les rendements et puretés distinguent explicitement le lactose cristallisé anhydre, "
        "l'α-lactose monohydraté et le lactose total (cristaux + lactose dissous entraîné dans le gâteau).",
        latex_expr=(
            r"Y_{\text{crist}} = 100\,\frac{m_{\text{crist,anh}}}{m_{\text{lac,conc}}}"
            r"\quad ;\quad"
            r"R_{\text{gâteau}} = 100\,\frac{m_{\text{gâteau,lac}}}{m_{\text{lac,conc}}}"
            r"\quad ;\quad"
            r"P_{\text{crist,sec}} = 100\,\frac{m_{\text{crist,mono}}}{m_{\text{sec,tot}}}"
            r"\quad ;\quad"
            r"P_{\text{lac,sec}} = 100\,\frac{m_{\text{sec,lac}}}{m_{\text{sec,tot}}}"
        ),
        note=(
            f"<b>Simulation active :</b> Y_crist = <b>{fmt_num(res['crystallization_yield_percent'], 2)} %</b> · "
            f"R_gâteau = <b>{fmt_num(res['cake_lactose_recovery_percent'], 2)} %</b> · "
            f"P_crist,sec = <b>{fmt_num(res['crystal_purity_dry_percent'], 2)} %</b> · "
            f"P_lac,sec = <b>{fmt_num(res['lactose_purity_dry_percent'], 2)} %</b>."
        ),
    )

    render_chart_with_download(
        _build_solubility_validation_fig(res["final_temperature_C"], res["solubility_kg_kg"]),
        filename="doc_solubilite_mcleod_validation",
        key="doc_sol_fig",
    )

    st.markdown("#### Validation numérique : McLeod (2007) vs données expérimentales Whittier (1944) / Hudson (1908)")
    val_rows = []
    for t_exp, s_exp in sorted(EXPERIMENTAL_SOLUBILITY_DATA.items()):
        s_calc = calculate_solubility(t_exp, "total")
        err_pct = (s_calc - s_exp) / s_exp * 100.0
        val_rows.append(
            {
                "Température (°C)": t_exp,
                "Expérimental (kg/kg)": f"{s_exp:.3f}",
                "McLeod 2007 (kg/kg)": f"{s_calc:.4f}",
                "Écart absolu": f"{s_calc - s_exp:+.4f}",
                "Écart relatif (%)": f"{err_pct:+.2f} %",
            }
        )
    st.dataframe(pd.DataFrame(val_rows), width="stretch", hide_index=True)
    st.caption(
        f"Note : la valeur {DOCUMENT_REFERENCE_SOLUBILITY:.2f} kg/kg à {DOCUMENT_REFERENCE_TEMPERATURE:.0f} °C "
        "issue du document projet est conservée uniquement à titre de comparaison et n'est pas injectée dans le solveur."
    )

# --------------------------------------------------------------------------
# ONGLET 5 — Optimisation SLSQP & Analyse Multicritère
# --------------------------------------------------------------------------
with tab_opt:
    st.markdown("### Formulation mathématique de l'optimisation sous contraintes (SLSQP)")
    _eq_card(
        "1. Problème d'optimisation multi-objectif pondérée",
        [("GUI/utils/simulation.py", ""), ("scipy.optimize.minimize", "gold"), ("SLSQP", "teal")],
        "Optimise simultanément le rendement de cristallisation et la consommation thermique d'évaporation "
        "par rapport au point de référence actif (<i>Y</i><sub>0</sub>, <i>E</i><sub>0</sub>).",
        latex_expr=(
            r"\min_{\mathbf{x}}\; J(\mathbf{x}) = w_E\,\frac{E_{\text{évap}}(\mathbf{x})}{E_0} - w_Y\,\frac{Y_{\text{crist}}(\mathbf{x})}{Y_0}"
            r"\qquad \text{s.c.}\quad"
            r"x_1 - x_0 \ge 0{,}05"
        ),
        note=(
            "<b>Vecteur de décision :</b> "
            "<code>x = [w_MS,OI , w_MS,evap , P_evap (kPa) , T_final (°C)]</code>. "
            "<b>Bornes par défaut :</b> <code>[0,10–0,28]</code>, <code>[0,45–0,72]</code>, "
            "<code>[15–50 kPa]</code>, <code>[8–25 °C]</code>. "
            "<b>Couplage thermique :</b> à chaque itération, "
            "<code>T_evap = min(T_sat(P_evap) + EPE_lac + 0,2 , 95 °C)</code> ; "
            "paliers décroissants reconstruits automatiquement autour de <code>T_final</code> "
            "(<code>maxiter = 60</code>, <code>ftol = 1e-4</code>)."
        ),
        accent="gold",
    )

    st.markdown("### Évaluation multicritère des filières (/100)")
    _eq_card(
        "2. Sous-scores normalisés et score global pondéré",
        [("multicriteria.py", ""), ("4 critères", "")],
        "Les pondérations utilisateur sont normalisées à somme unitaire (∑ <i>w<sub>k</sub></i> = 1), "
        "puis chaque sous-score est borné dans [0, 100].",
        latex_expr=(
            r"\begin{aligned}"
            r"S_{\text{rend}} &= \text{clip}\!\left(65\,\frac{Y_{\text{crist}}}{95} + 35\,\frac{P_{\text{lac,sec}}}{100},\,0,\,100\right) \\"
            r"S_{\text{énerg}} &= \text{clip}\!\left(100 - \max\!\left(0,\,0{,}55\left(\frac{1000\,E_{\text{évap}}}{\dot{m}_{\text{alim}}} - 45\right)\right),\,0,\,100\right) \\"
            r"S_{\text{coprod}} &= \text{clip}\!\left(0{,}55\,R_{\text{prot,WPC}} + 0{,}45\,R_{\text{eau,OI+vap}},\,0,\,100\right) \\"
            r"S_{\text{global}} &= \tilde{w}_1\,S_{\text{rend}} + \tilde{w}_2\,S_{\text{énerg}} + \tilde{w}_3\,S_{\text{coprod}} + \tilde{w}_4\,S_{\text{simpl}}"
            r"\end{aligned}"
        ),
        note=(
            "<b>Préréglages disponibles :</b> Équilibré, Rendement Lactose Max, Sobriété Énergétique. "
            "Les scores de simplicité opératoire sont fixés par filière (A : 82 · B : 62 · C : 90 · E : 78)."
        ),
    )

    c_mc1, c_mc2 = st.columns([1.0, 1.3], gap="medium")
    with c_mc1:
        st.markdown("#### Préréglages de pondération (%)")
        pre_df = pd.DataFrame(
            [
                {
                    "Préréglage": name,
                    "Rendement & pureté": w["yield_purity"],
                    "Sobriété énergie": w["energy_sobriety"],
                    "Co-produits": w["coproduct_recovery"],
                    "Simplicité": w["simplicity"],
                }
                for name, w in WEIGHT_PRESETS.items()
            ]
        )
        st.dataframe(pre_df, width="stretch", hide_index=True)
    with c_mc2:
        st.markdown("#### Filières comparées dans la matrice")
        cfgs_df = pd.DataFrame(
            [
                {
                    "ID": cfg["id"],
                    "Filière": cfg["name"].split("·")[-1].strip(),
                    "Tags": " · ".join(cfg["tags"]),
                    "Simplicité": cfg["simplicity_score"],
                }
                for cfg in build_process_configurations(params)
            ]
        )
        st.dataframe(cfgs_df, width="stretch", hide_index=True)

# --------------------------------------------------------------------------
# ONGLET 6 — Hypothèses, Limites & Bibliographie
# --------------------------------------------------------------------------
with tab_lim:
    st.markdown("### Hypothèses principales, limites identifiées et pistes d'amélioration")
    lim_df = pd.DataFrame(
        [
            ("Régime stationnaire", "Aucune accumulation massique ou thermique", "Bilan dynamique batch / continu à intégrer"),
            ("Absence de cinétique cristalline", "L'équilibre thermodynamique final est supposé atteint (temps et agitation informatifs)", "Ajouter lois de nucléation B, croissance G et bilan de population"),
            ("Effet matrice sur la solubilité", "Corrélation McLeod (2007) établie dans l'eau pure ; sels minéraux et protéines négligés", "Introduire un facteur correctif expérimental lactosérum doux/acide"),
            ("EPE à forte concentration", "Loi ébullioscopique idéale ; minéraux estimés (M = 65 g/mol, i = 1,8)", "Utiliser une spéciation ionique (Ca, K, Na, Cl, PO₄, citrate) et modèle non idéal"),
            ("Détente flash non explicite", "Si T_alim > T_evap, avertissement affiché sans modèle de flash adiabatique", "Coupler un séparateur flash en tête d'évaporateur"),
            ("Énergies auxiliaires exclues", "Seules l'évaporation, la MVR, le refroidissement sensible et ΔH_cryst sont calculés", "Ajouter pompes UF/OI, agitation, centrifugation, sécheur et pertes parois"),
            ("MVR simplifiée", "Vapeur assimilée à un gaz parfait polytropique (γ = 1,32) sans désurchauffe détaillée", "Remplacer par diagramme h–s réel IAPWS-IF97 + pertes de charge échangeur"),
            ("Domaine polymorphique", "Corrélation limitée à T ≤ 93,5 °C (α-lactose monohydraté)", "Étendre au régime β-lactose anhydre si T ≥ 93,5 °C"),
        ],
        columns=["Aspect", "Hypothèse / Limite actuelle", "Amélioration recommandée"],
    )
    st.dataframe(lim_df, width="stretch", hide_index=True)

    st.markdown("### Références bibliographiques effectivement utilisées dans le code")
    refs = [
        ("REF1", "McLeod, J. (2007). <i>Nucleation and growth of alpha-lactose monohydrate crystals</i>. Thèse de doctorat (PhD), Massey University, Nouvelle-Zélande. — Corrélation de solubilité totale <code>S_tot(T)</code> implémentée dans <code>sol_liq_eq.py</code>."),
        ("REF2", "Roetman, K. &amp; Buma, T. J. (1974). <i>Temperature dependence of the equilibrium β/α ratio of lactose in aqueous solution</i>. Netherlands Milk and Dairy Journal, 28, 155–165. — Constante de mutarotation <code>Km(T)</code> dans <code>sol_liq_eq.py</code>."),
        ("REF3", "Visser, R. A. (1982). <i>Supersaturation of alpha-lactose in aqueous solutions in mutarotation equilibrium</i>. Netherlands Milk and Dairy Journal, 36, 89–101. — Interprétation de l'équilibre α/β."),
        ("REF4", "Whittier, E. O. (1944) ; Hudson, C. S. (1908). Données expérimentales de référence de solubilité du lactose dans l'eau utilisées pour la validation croisée dans <code>sol_liq_eq.py</code>."),
        ("REF5", "Choi, Y. &amp; Okos, M. R. (1986). <i>Effects of temperature and composition on the thermal properties of foods</i>. In: Food Engineering and Process Applications, Vol. 1. Elsevier Applied Science. — Corrélations polynomiales <code>Cp(T)</code> dans <code>thermodynamics.py</code>."),
        ("REF6", "IAPWS-IF97 (1997). <i>International Association for the Properties of Water and Steam — Industrial Formulation 1997</i>. — Ajustement quadratique de la chaleur latente <code>h_fg(T)</code> entre 0 et 100 °C dans <code>thermodynamics.py</code>."),
        ("REF7", "NIST Chemistry WebBook — Constantes d'Antoine pour l'eau liquide (<i>A</i> = 8,07131 ; <i>B</i> = 1730,63 ; <i>C</i> = 233,426 ; <i>P</i> en mmHg, <i>T</i> en °C). — Utilisées dans <code>thermodynamics.py</code>."),
        ("REF8", "Virtanen, P. et al. (2020). <i>SciPy 1.0: fundamental algorithms for scientific computing in Python</i>. Nature Methods, 17, 261–272. — Solveur d'optimisation sous contraintes <code>SLSQP</code> (<code>scipy.optimize.minimize</code>) dans <code>GUI/utils/simulation.py</code>."),
    ]
    for ref_id, text in refs:
        st.markdown(
            f'<div class="doc-ref-item"><span class="doc-ref-id">{ref_id}</span>{text}</div>',
            unsafe_allow_html=True,
        )

    st.info(
        f"Référence interne projet : valeur de solubilité mentionnée {DOCUMENT_REFERENCE_SOLUBILITY:.2f} kg/kg "
        f"à {DOCUMENT_REFERENCE_TEMPERATURE:.0f} °C (comparée dans l'onglet 4 et sur le Dashboard, "
        "non substituée à la corrélation de McLeod 2007)."
    )
