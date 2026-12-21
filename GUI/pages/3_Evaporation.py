"""
Page 3 – Vacuum Evaporation : Simulation temps réel de l'évaporation sous vide.
"""

from pathlib import Path
import sys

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
    TEAL,
    apply_scientific_layout,
    build_mvr_comparison_chart,
    render_chart_with_download,
    style_secondary_yaxis,
)
from GUI.components.equipment_visuals import render_equipment_schematic_svg
from GUI.components.metrics import (
    render_export_toolbar,
    render_kpi_card,
    render_methodology_panel,
    render_page_header,
)
from GUI.components.sidebar import render_sidebar
from GUI.utils.formatting import fmt_num
from GUI.utils.mvr import compute_mvr_performance, get_mvr_state, set_mvr_state
from GUI.utils.simulation import (
    Stream,
    calculate_boiling_point_elevation,
    calculate_latent_heat_water,
    calculate_mixture_cp,
    calculate_total_evaporation_energy,
    calculate_water_saturation_temperature,
    check_mass_balance,
    get_active_params,
    set_active_params,
)


st.set_page_config(
    page_title="Vacuum Evaporation | LactoSim Studio",
    page_icon="♨️",
    layout="wide",
)

sim_global = render_sidebar()
active_p = get_active_params()
ro_stream = sim_global["streams"]["permeate_ro"]

render_page_header(
    eyebrow="Page 3 · Évaporation sous vide",
    title="Vacuum Evaporation — Concentration thermique sous vide",
    subtitle=(
        "Simulation en temps réel de l'évaporateur sous vide : bilans matière, "
        "température d'ébullition (Antoine), chaleur latente (IAPWS-IF97), "
        "capacité thermique (Choi & Okos) et élévation du point d'ébullition."
    ),
)

col_ctrl, col_out = st.columns([1.0, 1.55])

with col_ctrl:
    st.markdown("#### Paramètres de l'évaporateur")
    feed_flow = st.number_input(
        "Débit d'alimentation évaporateur (kg/h)",
        min_value=10.0,
        max_value=50000.0,
        value=float(round(ro_stream.total_flow, 2)),
        step=10.0,
    )
    init_dm_pct = st.slider(
        "Taux de matière sèche initial (%)",
        min_value=2.0,
        max_value=45.0,
        value=float(round(ro_stream.dry_matter_fraction * 100.0, 2)),
        step=0.5,
    )
    feed_temp = st.slider(
        "Température d'entrée dans l'évaporateur (°C)",
        min_value=5.0,
        max_value=90.0,
        value=float(active_p["feed_temperature"]),
        step=0.5,
    )
    evap_pressure = st.slider(
        "Pression opératoire absolue (kPa)",
        min_value=5.0,
        max_value=101.3,
        value=float(active_p["evap_pressure"]),
        step=1.0,
    )
    evap_temp = st.slider(
        "Température d'ébullition imposée (°C)",
        min_value=25.0,
        max_value=100.0,
        value=float(active_p["evap_temperature"]),
        step=0.5,
    )

    spec_mode = st.radio(
        "Spécification de concentration :",
        options=["Matière sèche cible (%)", "Débit d'eau évaporée (kg/h)"],
        horizontal=True,
    )

    init_dm = init_dm_pct / 100.0
    dm_mass = feed_flow * init_dm
    water_in = feed_flow - dm_mass

    if spec_mode == "Matière sèche cible (%)":
        target_dm_pct = st.slider(
            "Matière sèche cible (%)",
            min_value=float(round(init_dm_pct + 1.0, 1)),
            max_value=80.0,
            value=max(float(active_p["evap_dry_matter"] * 100.0), float(round(init_dm_pct + 1.0, 1))),
            step=0.5,
        )
        target_dm = target_dm_pct / 100.0
        conc_total = dm_mass / target_dm
        evap_water = water_in - (conc_total - dm_mass)
    else:
        max_evap = max(water_in - 0.1, 0.1)
        default_evap = min(float(round(sim_global["results"]["evaporated_water_kg_h"], 1)), max_evap)
        evap_water = st.slider(
            "Débit d'eau évaporée (kg/h)",
            min_value=0.0,
            max_value=float(round(max_evap, 1)),
            value=default_evap,
            step=1.0,
        )
        conc_total = feed_flow - evap_water
        target_dm = dm_mass / conc_total
        target_dm_pct = target_dm * 100.0

    if st.button("Appliquer P, T et MS cible au jumeau global", type="primary", width="stretch"):
        updated = get_active_params()
        updated["evap_pressure"] = float(evap_pressure)
        updated["evap_temperature"] = float(evap_temp)
        updated["evap_dry_matter"] = float(round(target_dm, 4))
        set_active_params(updated)
        st.success("Paramètres d'évaporation enregistrés dans le jumeau global.")
        st.rerun()

    st.markdown("---")
    st.markdown("#### Recompression Mécanique (MVR)")
    mvr_cfg = get_mvr_state()
    mvr_on = st.toggle("Activer la boucle MVR", value=mvr_cfg["mvr_enabled"], key="ev_mvr_on")
    mvr_dt = st.slider("Pincement ΔT calandre (°C)", 3.0, 15.0, mvr_cfg["mvr_delta_t_pinch"], 0.5, disabled=not mvr_on, key="ev_mvr_dt")
    mvr_eta = st.slider("Rendement compresseur η", 0.50, 0.90, mvr_cfg["mvr_efficiency"], 0.02, disabled=not mvr_on, key="ev_mvr_eta")
    if mvr_on != mvr_cfg["mvr_enabled"] or mvr_dt != mvr_cfg["mvr_delta_t_pinch"] or mvr_eta != mvr_cfg["mvr_efficiency"]:
        set_mvr_state(mvr_on, mvr_dt, mvr_eta)

# Calculs physiques via Python/models/
# Répartition proportionnelle des solutés à partir du perméat RO actif
ro_dm = max(ro_stream.dry_matter_flow, 1e-9)
lac_share = ro_stream.flows["lactose"] / ro_dm
prot_share = ro_stream.flows["proteines"] / ro_dm
min_share = ro_stream.flows["mineraux"] / ro_dm

inlet_stream = Stream(
    "ALIM_EVAP",
    {
        "eau": water_in,
        "lactose": dm_mass * lac_share,
        "proteines": dm_mass * prot_share,
        "mineraux": dm_mass * min_share,
    },
)
conc_water = water_in - evap_water
vapor_stream = Stream("VAPEUR", {"eau": evap_water})
conc_stream = Stream(
    "CONCENTRE",
    {
        "eau": conc_water,
        "lactose": inlet_stream.flows["lactose"],
        "proteines": inlet_stream.flows["proteines"],
        "mineraux": inlet_stream.flows["mineraux"],
    },
)
evap_balance = check_mass_balance([inlet_stream], [vapor_stream, conc_stream])

t_sat = calculate_water_saturation_temperature(evap_pressure)
h_fg = calculate_latent_heat_water(t_sat)
cp_mix = calculate_mixture_cp(
    inlet_stream.mass_fractions,
    temperature_C=0.5 * (feed_temp + evap_temp),
)
energy = calculate_total_evaporation_energy(
    evaporated_water_flow=evap_water,
    feed_flow=feed_flow,
    cp=cp_mix,
    initial_temp=feed_temp,
    evaporation_temp=evap_temp,
    pressure_kpa=evap_pressure,
)
bpe = calculate_boiling_point_elevation(
    lactose_mass=conc_stream.flows["lactose"],
    water_mass=conc_stream.flows["eau"],
    mineral_mass=conc_stream.flows["mineraux"],
)
spec_energy_water = energy["total_kW"] / evap_water if evap_water > 0 else 0.0
spec_energy_dm = energy["total_kW"] / dm_mass if dm_mass > 0 else 0.0
mvr_data = compute_mvr_performance(
    evaporated_water_kg_h=evap_water,
    evap_pressure_kpa=evap_pressure,
    evap_temp_C=evap_temp,
    bpe_lactose_C=bpe["bpe_lactose_C"],
    preheating_kW=energy["preheating_kW"],
    vaporization_kW=energy["evaporation_kW"],
    delta_t_pinch_C=mvr_dt,
    compressor_efficiency=mvr_eta,
    mvr_enabled=mvr_on,
)

with col_out:
    if evap_temp < t_sat:
        st.warning(
            f"Attention physique : T_ébullition imposée ({evap_temp:.1f} °C) < T_sat eau pure ({t_sat:.2f} °C à {evap_pressure:.1f} kPa). "
            "L'ébullition ne peut pas avoir lieu à cette pression sans abaisser P ou augmenter T."
        )
    elif evap_temp < t_sat + bpe["bpe_lactose_C"]:
        st.info(
            f"Note EPE : T_sat eau pure = {t_sat:.2f} °C ; avec l'EPE idéale du lactose (+{bpe['bpe_lactose_C']:.2f} °C), "
            f"la température d'ébullition effective est d'au moins {t_sat + bpe['bpe_lactose_C']:.2f} °C."
        )

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "Concentration finale",
            fmt_num(target_dm_pct, 2),
            "% MS",
            f"Débit concentré : {fmt_num(conc_total, 2)} kg/h",
            accent="navy",
        )
    with k2:
        render_kpi_card(
            "Eau évaporée",
            fmt_num(evap_water, 2),
            "kg/h",
            f"T_sat({evap_pressure:.0f} kPa) = {t_sat:.2f} °C",
            accent="gold",
        )
    with k3:
        render_kpi_card(
            "Puissance thermique",
            fmt_num(energy["total_kW"], 2),
            "kW",
            f"Préch. {energy['preheating_kW']:.1f} + Vap. {energy['evaporation_kW']:.1f} kW",
            accent="success",
        )

    k4, k5, k6 = st.columns(3)
    with k4:
        render_kpi_card(
            "Énergie / kg eau évap.",
            fmt_num(spec_energy_water, 3),
            "kWh/kg",
            f"h_fg = {h_fg:.1f} kJ/kg",
            accent="gold",
        )
    with k5:
        render_kpi_card(
            "Énergie / kg MS",
            fmt_num(spec_energy_dm, 3),
            "kWh/kg MS",
            f"Cp moyen = {cp_mix:.3f} kJ/(kg·K)",
            accent="navy",
        )
    with k6:
        render_kpi_card(
            "EPE idéale lactose",
            f"+{bpe['bpe_lactose_C']:.2f}",
            "°C",
            f"Avec minéraux (est.) : +{bpe['bpe_total_ideal_C']:.2f} °C",
            accent="warning",
        )

    # Graphique 1 : Évolution de la concentration et de la puissance selon l'eau évaporée
    evap_grid = np.linspace(0.0, max(water_in * 0.92, 1.0), 40)
    dm_curve = [(dm_mass / (feed_flow - ew)) * 100.0 for ew in evap_grid]
    energy_curve = [
        calculate_total_evaporation_energy(ew, feed_flow, cp_mix, feed_temp, evap_temp, evap_pressure)["total_kW"]
        for ew in evap_grid
    ]

    fig_conc = go.Figure()
    fig_conc.add_trace(
        go.Scatter(
            x=evap_grid,
            y=dm_curve,
            mode="lines",
            name="Matière sèche concentré (%)",
            line=dict(color=NAVY, width=3),
        )
    )
    fig_conc.add_trace(
        go.Scatter(
            x=[evap_water],
            y=[target_dm_pct],
            mode="markers",
            name="Point opératoire",
            marker=dict(color=GOLD, size=12, line=dict(color=NAVY, width=2)),
        )
    )
    fig_conc.add_trace(
        go.Scatter(
            x=evap_grid,
            y=energy_curve,
            mode="lines",
            name="Puissance totale (kW)",
            line=dict(color=TEAL, width=2.5, dash="dash"),
            yaxis="y2",
        )
    )
    fig_conc = apply_scientific_layout(
        fig_conc,
        title="Évolution de la concentration et de la puissance thermique",
        xaxis_title="Débit d'eau évaporée (kg/h)",
        yaxis_title="Matière sèche du concentré (%)",
        height=390,
    )
    style_secondary_yaxis(fig_conc, "Puissance thermique (kW)", TEAL)
    render_chart_with_download(fig_conc, "evap_concentration_energie", "evap_conc")

# Section MVR & Schéma technique évaporateur
st.markdown("### Schéma de l'évaporateur & Performance MVR")
col_ev_svg, col_ev_mvr = st.columns([1.15, 1.0])
with col_ev_svg:
    render_equipment_schematic_svg("EVAP", sim_global, mvr_data, height=385)
with col_ev_mvr:
    render_chart_with_download(
        build_mvr_comparison_chart(energy, mvr_data),
        "evap_mvr_comparaison",
        "evap_mvr_cmp",
    )

# Graphique 2 : Sensibilité à la pression sous vide
p_grid = np.linspace(10.0, 101.3, 35)
tsat_grid = [calculate_water_saturation_temperature(p_val) for p_val in p_grid]
q_vap_grid = [
    calculate_total_evaporation_energy(
        evap_water, feed_flow, cp_mix, feed_temp, t_s + bpe["bpe_lactose_C"], p_val
    )["total_kW"]
    for p_val, t_s in zip(p_grid, tsat_grid)
]

fig_p = go.Figure()
fig_p.add_trace(
    go.Scatter(x=p_grid, y=tsat_grid, mode="lines", name="T_sat eau pure (°C)", line=dict(color=NAVY, width=3))
)
fig_p.add_trace(
    go.Scatter(
        x=p_grid,
        y=q_vap_grid,
        mode="lines",
        name="Puissance totale à T_ébull = T_sat + EPE (kW)",
        line=dict(color=GOLD, width=2.5),
        yaxis="y2",
    )
)
fig_p = apply_scientific_layout(
    fig_p,
    title="Impact de la pression sous vide sur T_sat et la puissance thermique",
    xaxis_title="Pression absolue (kPa)",
    yaxis_title="Température de saturation (°C)",
    height=370,
)
style_secondary_yaxis(fig_p, "Puissance (kW)", GOLD)
render_chart_with_download(fig_p, "evap_pression_tsat", "evap_press")

# Export bilan évaporation
evap_df = pd.DataFrame(
    [
        {"Courant": "Alimentation évap.", "Débit (kg/h)": round(inlet_stream.total_flow, 3), "Eau (kg/h)": round(inlet_stream.flows["eau"], 3), "MS (kg/h)": round(inlet_stream.dry_matter_flow, 3), "MS (%)": round(init_dm_pct, 2)},
        {"Courant": "Vapeur évaporée", "Débit (kg/h)": round(vapor_stream.total_flow, 3), "Eau (kg/h)": round(vapor_stream.flows["eau"], 3), "MS (kg/h)": 0.0, "MS (%)": 0.0},
        {"Courant": "Concentré", "Débit (kg/h)": round(conc_stream.total_flow, 3), "Eau (kg/h)": round(conc_stream.flows["eau"], 3), "MS (kg/h)": round(conc_stream.dry_matter_flow, 3), "MS (%)": round(target_dm_pct, 2)},
    ]
)
st.markdown(f"**Fermeture du bilan matière évaporateur :** {'Équilibré (écart = 0,0 kg/h)' if evap_balance['is_balanced'] else 'Déséquilibre'}")
st.dataframe(evap_df, width="stretch", hide_index=True)
render_export_toolbar(extra_sheets={"Evaporation": evap_df}, prefix="evaporation_simulation", key_prefix="evap_exp")
render_methodology_panel()
