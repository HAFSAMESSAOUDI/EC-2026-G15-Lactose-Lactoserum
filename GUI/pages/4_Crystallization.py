"""
Page 4 – Controlled Crystallization : Simulation interactive de la cristallisation.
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
    RUST,
    TEAL,
    apply_scientific_layout,
    build_multistage_cryst_chart,
    build_solubility_curve_chart,
    render_chart_with_download,
)
from GUI.components.metrics import (
    render_export_toolbar,
    render_kpi_card,
    render_methodology_panel,
    render_page_header,
)
from GUI.components.sidebar import render_sidebar
from GUI.utils.formatting import fmt_num
from GUI.utils.simulation import (
    ALPHA_BETA_TRANSITION_TEMP_C,
    DOCUMENT_REFERENCE_SOLUBILITY,
    EXPERIMENTAL_SOLUBILITY_DATA,
    MIN_VALID_TEMP_C,
    calculate_absolute_supersaturation,
    calculate_cake_separation,
    calculate_crystallization_yield,
    calculate_crystallized_lactose,
    calculate_multistage_crystallization,
    calculate_saturation_ratio,
    calculate_solubility,
    calculate_supersaturation,
    classify_solution_state,
    get_active_params,
    set_active_params,
)


st.set_page_config(
    page_title="Controlled Crystallization | LactoSim Studio",
    page_icon="❄️",
    layout="wide",
)

sim_global = render_sidebar()
active_p = get_active_params()
conc_stream = sim_global["streams"]["concentrate"]

render_page_header(
    eyebrow="Page 4 · Cristallisation contrôlée",
    title="Controlled Crystallization — Équilibre & profils de refroidissement",
    subtitle=(
        "Simulation thermodynamique de la cristallisation de l'α-lactose monohydraté : "
        "solubilité (McLeod, 2007), mutarotation (Roetman & Buma, 1974), sursaturation, "
        "paliers de refroidissement et comparaison de profils."
    ),
)

col_ctrl, col_out = st.columns([1.05, 1.5])

with col_ctrl:
    st.markdown("#### Paramètres de cristallisation")

    input_mode = st.radio(
        "Définition de la charge initiale :",
        options=["Masses lactose & eau (kg/h)", "Rapport lactose/eau (kg/kg)"],
        horizontal=True,
    )

    if input_mode == "Masses lactose & eau (kg/h)":
        lactose_mass = st.number_input(
            "Masse de lactose anhydre initiale (kg/h)",
            min_value=0.1,
            max_value=5000.0,
            value=float(round(conc_stream.flows["lactose"], 2)),
            step=1.0,
        )
        water_mass = st.number_input(
            "Masse d'eau initiale (kg/h)",
            min_value=0.5,
            max_value=5000.0,
            value=float(round(conc_stream.flows["eau"], 2)),
            step=1.0,
        )
        ratio_lac_eau = lactose_mass / water_mass
    else:
        water_mass = st.number_input(
            "Masse d'eau initiale (kg/h)",
            min_value=0.5,
            max_value=5000.0,
            value=float(round(conc_stream.flows["eau"], 2)),
            step=1.0,
        )
        ratio_lac_eau = st.slider(
            "Rapport initial lactose / eau (kg/kg)",
            min_value=0.10,
            max_value=3.00,
            value=float(round(conc_stream.flows["lactose"] / conc_stream.flows["eau"], 3)),
            step=0.02,
        )
        lactose_mass = water_mass * ratio_lac_eau

    n_stages = st.slider("Nombre d'étapes de refroidissement", min_value=1, max_value=5, value=3)
    default_temps = [45.0, 30.0, 15.0, 10.0, 5.0]
    stage_temps = []
    st.markdown("**Températures des paliers (strictement décroissantes, °C) :**")
    t_cols = st.columns(n_stages)
    for i in range(n_stages):
        with t_cols[i]:
            val = st.number_input(
                f"T{i+1} (°C)",
                min_value=float(MIN_VALID_TEMP_C),
                max_value=float(ALPHA_BETA_TRANSITION_TEMP_C),
                value=float(
                    active_p["crystallization_temperatures"][i]
                    if i < len(active_p["crystallization_temperatures"])
                    else default_temps[i]
                ),
                step=1.0,
                key=f"cryst_t_{i}",
            )
            stage_temps.append(val)

    cryst_time = st.slider(
        "Temps de séjour (h) — informatif",
        min_value=1.0,
        max_value=24.0,
        value=float(active_p["crystallization_time"]),
        step=0.5,
        help="Paramètre opératoire sans modèle cinétique : le calcul suppose l'équilibre atteint.",
    )
    account_hyd = st.checkbox(
        "Prendre en compte l'eau de cristallisation (α-monohydraté)",
        value=bool(active_p["account_for_hydration"]),
    )
    sol_mode = st.radio(
        "Solubilité utilisée :",
        options=["Corrélation McLeod (2007) — recommandée", "Solubilité manuelle (diagnostic uniquement)"],
    )
    manual_sol = None
    if sol_mode.startswith("Solubilité manuelle"):
        manual_sol = st.slider(
            "Solubilité imposée à T_finale (kg/kg eau)",
            min_value=0.05,
            max_value=0.50,
            value=float(DOCUMENT_REFERENCE_SOLUBILITY),
            step=0.005,
        )

    temps_valid = all(stage_temps[i] > stage_temps[i + 1] for i in range(len(stage_temps) - 1))
    if not temps_valid:
        st.error("Les températures des paliers doivent être strictement décroissantes.")
        st.stop()

    if st.button("Appliquer ce profil de refroidissement au jumeau global", type="primary", width="stretch"):
        updated = get_active_params()
        updated["crystallization_temperatures"] = [float(t) for t in stage_temps]
        updated["crystallization_time"] = float(cryst_time)
        updated["account_for_hydration"] = bool(account_hyd)
        set_active_params(updated)
        st.success("Profil de refroidissement enregistré.")
        st.rerun()

# Calculs scientifiques
t_final = stage_temps[-1]
multistage = calculate_multistage_crystallization(
    lactose_mass=lactose_mass,
    water_mass=water_mass,
    temperatures=stage_temps,
    account_for_hydration=account_hyd,
)
final_res = multistage["final"]

if manual_sol is not None:
    # Calcul diagnostic avec solubilité utilisateur à T_final (sans modifier Python/)
    alpha_w = 18.015 / 342.30 if account_hyd else 0.0
    max_diss = water_mass * manual_sol
    if lactose_mass <= max_diss:
        cryst_anh = 0.0
    else:
        cryst_anh = (lactose_mass - max_diss) / (1.0 - alpha_w * manual_sol)
        cryst_anh = min(cryst_anh, lactose_mass)
    w_cryst = alpha_w * cryst_anh
    diss_lac = lactose_mass - cryst_anh
    sol_used = manual_sol
    sr_init = ratio_lac_eau / sol_used
    sigma_init = sr_init - 1.0
    state_label = classify_solution_state(sr_init)
    yield_pct = calculate_crystallization_yield(lactose_mass, cryst_anh)
else:
    cryst_anh = final_res["crystallized_lactose_kg"]
    w_cryst = final_res["water_of_crystallization_kg"]
    diss_lac = final_res["dissolved_lactose_kg"]
    sol_used = final_res["solubility_kg_per_kg_water"]
    sr_init = calculate_saturation_ratio(lactose_mass, water_mass, t_final)
    sigma_init = calculate_supersaturation(lactose_mass, water_mass, t_final)
    state_label = classify_solution_state(sr_init)
    yield_pct = calculate_crystallization_yield(lactose_mass, cryst_anh)

cryst_mono = cryst_anh + w_cryst

with col_out:
    st.info(
        "Transparence scientifique : aucune cinétique de nucléation ou de croissance n'est implémentée "
        "dans `Python/models/`. Les masses calculées correspondent à l'équilibre thermodynamique ; "
        f"le temps de cristallisation ({cryst_time:.1f} h) est affiché comme consigne opératoire."
    )

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "Solubilité à T_finale",
            fmt_num(sol_used, 4),
            "kg/kg eau",
            f"À {t_final:.1f} °C ({'Manuelle' if manual_sol else 'McLeod 2007'})",
            accent="navy",
        )
    with k2:
        render_kpi_card(
            "Sursaturation initiale",
            fmt_num(sr_init, 3),
            f"(σ = {sigma_init:+.2f})",
            f"État : {state_label} | C₀ = {ratio_lac_eau:.2f}",
            accent="gold",
        )
    with k3:
        render_kpi_card(
            "Rendement cristallisation",
            fmt_num(yield_pct, 2),
            "%",
            f"Dissous restant : {diss_lac:.2f} kg/h",
            accent="success",
        )

    k4, k5, k6 = st.columns(3)
    with k4:
        render_kpi_card(
            "Lactose anhydre cristallisé",
            fmt_num(cryst_anh, 2),
            "kg/h",
            f"Eau de crist. : {w_cryst:.2f} kg/h",
            accent="navy",
        )
    with k5:
        render_kpi_card(
            "α-lactose monohydraté",
            fmt_num(cryst_mono, 2),
            "kg/h",
            "Forme stable < 93,5 °C",
            accent="gold",
        )
    with k6:
        sep_preview = calculate_cake_separation(
            {
                "crystallized_lactose_kg": cryst_anh,
                "water_of_crystallization_kg": w_cryst,
                "free_water_kg": max(water_mass - w_cryst, 0.0),
                "dissolved_lactose_kg": diss_lac,
            },
            protein_mass=conc_stream.flows["proteines"],
            mineral_mass=conc_stream.flows["mineraux"],
            mother_liquor_retention=active_p["cake_water_retention"],
        )
        render_kpi_card(
            "Pureté cristaux (sec)",
            fmt_num(sep_preview["metrics"]["crystal_purity_dry_percent"], 2),
            "%",
            f"Rétention LM : {active_p['cake_water_retention']*100:.1f} %",
            accent="navy",
        )

    # Graphique 1 : Solubilité vs Température
    t_grid = np.linspace(0.0, 90.0, 91)
    s_tot_grid = [calculate_solubility(float(t), "total") for t in t_grid]
    s_alpha_grid = [calculate_solubility(float(t), "alpha") for t in t_grid]
    s_beta_grid = [calculate_solubility(float(t), "beta") for t in t_grid]
    exp_t = sorted(EXPERIMENTAL_SOLUBILITY_DATA.keys())
    exp_s = [EXPERIMENTAL_SOLUBILITY_DATA[t] for t in exp_t]

    fig_sol = build_solubility_curve_chart(
        t_grid, s_tot_grid, s_alpha_grid, s_beta_grid, exp_t, exp_s, t_final, ratio_lac_eau
    )
    render_chart_with_download(fig_sol, "crist_solubilite", "cryst_sol")

# Graphiques 2 & 3 : Sursaturation & Masse cristallisée selon T
col_g1, col_g2 = st.columns(2)
with col_g1:
    t_sub = np.linspace(5.0, 80.0, 50)
    sr_curve = [calculate_saturation_ratio(lactose_mass, water_mass, float(t)) for t in t_sub]
    sigma_curve = [calculate_supersaturation(lactose_mass, water_mass, float(t)) for t in t_sub]
    fig_sup = go.Figure()
    fig_sup.add_trace(go.Scatter(x=t_sub, y=sr_curve, mode="lines", name="Rapport de saturation Sr = C₀/Cs", line=dict(color=NAVY, width=3)))
    fig_sup.add_trace(go.Scatter(x=t_sub, y=sigma_curve, mode="lines", name="Sursaturation relative σ = Sr - 1", line=dict(color=GOLD, width=2.5, dash="dash")))
    fig_sup.add_hline(
        y=1.0,
        line_dash="dot",
        line_color=RUST,
        annotation_text="Seuil saturation (Sr = 1)",
        annotation_font_color=RUST,
        annotation_bgcolor="rgba(15, 29, 48, 0.85)",
    )
    fig_sup = apply_scientific_layout(
        fig_sup,
        title="Sursaturation initiale en fonction de la température",
        xaxis_title="Température (°C)",
        yaxis_title="Indice adimensionnel (-)",
        height=360,
    )
    render_chart_with_download(fig_sup, "crist_sursaturation", "cryst_sup")

with col_g2:
    cryst_curve = [
        calculate_crystallized_lactose(lactose_mass, water_mass, float(t), account_hyd)["crystallized_lactose_kg"]
        for t in t_sub
    ]
    diss_curve = [
        calculate_crystallized_lactose(lactose_mass, water_mass, float(t), account_hyd)["dissolved_lactose_kg"]
        for t in t_sub
    ]
    fig_mc = go.Figure()
    fig_mc.add_trace(go.Scatter(x=t_sub, y=cryst_curve, mode="lines", name="Lactose anhydre cristallisé (kg/h)", line=dict(color=NAVY, width=3)))
    fig_mc.add_trace(go.Scatter(x=t_sub, y=diss_curve, mode="lines", name="Lactose dissous à l'équilibre (kg/h)", line=dict(color=TEAL, width=2.5)))
    fig_mc = apply_scientific_layout(
        fig_mc,
        title="Masse cristallisée et dissoute selon la température finale",
        xaxis_title="Température finale (°C)",
        yaxis_title="Débit massique (kg/h)",
        height=360,
    )
    render_chart_with_download(fig_mc, "crist_masse_vs_T", "cryst_mass_t")

# Graphique 4 : Paliers du profil actuel + comparaison de profils de refroidissement
col_p1, col_p2 = st.columns(2)
with col_p1:
    render_chart_with_download(
        build_multistage_cryst_chart(multistage["stages"]),
        "crist_paliers_actuels",
        "cryst_stages",
    )

with col_p2:
    profiles = {
        "1 palier (15 °C)": [15.0],
        "2 paliers (35 → 15 °C)": [35.0, 15.0],
        "3 paliers nominal (45 → 30 → 15 °C)": [45.0, 30.0, 15.0],
        "Refroidissement poussé (45 → 25 → 8 °C)": [45.0, 25.0, 8.0],
        "Profil utilisateur": stage_temps,
    }
    prof_rows = []
    for pname, ptemps in profiles.items():
        pm = calculate_multistage_crystallization(lactose_mass, water_mass, ptemps, account_hyd)
        pf = pm["final"]
        prof_rows.append(
            {
                "Profil": pname,
                "T_finale (°C)": ptemps[-1],
                "Cristallisé (kg/h)": round(pf["crystallized_lactose_kg"], 2),
                "Rendement (%)": round(calculate_crystallization_yield(lactose_mass, pf["crystallized_lactose_kg"]), 2),
                "Sr initial max": round(pm["stages"][0]["saturation_ratio_inlet"], 2),
            }
        )
    df_prof = pd.DataFrame(prof_rows)
    fig_prof = go.Figure(
        data=[
            go.Bar(
                x=df_prof["Profil"],
                y=df_prof["Rendement (%)"],
                marker_color=[TEAL, TEAL, NAVY, GOLD, RUST],
                text=[f"{v:.2f}%" for v in df_prof["Rendement (%)"]],
                textposition="outside",
                textfont=dict(color="#F1F5F9", size=11.5),
                cliponaxis=False,
            )
        ]
    )
    fig_prof = apply_scientific_layout(
        fig_prof,
        title="Comparaison de profils de refroidissement",
        xaxis_title="Profil",
        yaxis_title="Rendement thermodynamique (%)",
        height=400,
    )
    max_y = max(df_prof["Rendement (%)"]) if not df_prof.empty else 100.0
    fig_prof.update_yaxes(range=[0, max(105.0, max_y * 1.16)])
    render_chart_with_download(fig_prof, "crist_comparaison_profils", "cryst_prof")

df_stages = pd.DataFrame(multistage["stages"])
st.markdown("#### Détail des paliers de refroidissement")
st.dataframe(df_stages, width="stretch", hide_index=True)
render_export_toolbar(
    extra_sheets={"Paliers_cristallisation": df_stages, "Comparaison_profils": df_prof},
    prefix="cristallisation_simulation",
    key_prefix="cryst_exp",
)
render_methodology_panel()
