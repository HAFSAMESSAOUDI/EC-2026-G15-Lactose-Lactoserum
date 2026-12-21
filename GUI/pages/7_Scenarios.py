"""
Page 7 – Scenario Lab : Création, duplication et comparaison de scénarios.
"""

from pathlib import Path
import sys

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
    render_chart_with_download,
    style_secondary_yaxis,
)
from GUI.components.metrics import (
    render_export_toolbar,
    render_methodology_panel,
    render_multicriteria_section,
    render_page_header,
)
from GUI.components.sidebar import render_sidebar
from GUI.utils.simulation import (
    create_scenario,
    duplicate_scenario,
    get_active_params,
    get_default_parameters,
    init_session_state,
    run_simulation,
    set_active_params,
    update_scenario,
)


st.set_page_config(
    page_title="Scenario Lab | LactoSim Studio",
    page_icon="🧪",
    layout="wide",
)

render_sidebar()
init_session_state()

render_page_header(
    eyebrow="Page 7 · Laboratoire de scénarios",
    title="Scenario Lab — Comparaison multi-scénarios",
    subtitle=(
        "Créez, modifiez, dupliquez et comparez vos scénarios opératoires "
        "(référence, haute récupération, personnalisé) avec sauvegarde en session et export."
    ),
)

scenarios = st.session_state["scenarios"]
scenario_names = [sc["name"] for sc in scenarios]

col_edit, col_comp = st.columns([1.05, 1.55])

with col_edit:
    st.markdown("#### Gestion & édition d'un scénario")
    selected_name = st.selectbox("Scénario sélectionné :", options=scenario_names, key="sc_select")
    selected_idx = scenario_names.index(selected_name)
    selected_sc = scenarios[selected_idx]
    sp = selected_sc["parameters"]

    with st.form("edit_scenario_form"):
        f_feed = st.number_input("Débit alimentation (kg/h)", 100.0, 50000.0, float(sp["feed_flow"]), 50.0)
        f_ro_on = st.checkbox("Osmose inverse active", value=bool(sp["ro_enabled"]))
        f_ro_dm = st.slider("MS cible OI (%)", 6.0, 35.0, float(sp["ro_dry_matter"] * 100.0), 0.5)
        f_ev_dm = st.slider("MS cible évaporateur (%)", 25.0, 78.0, float(sp["evap_dry_matter"] * 100.0), 0.5)
        f_ev_p = st.slider("Pression évaporateur (kPa)", 5.0, 101.3, float(sp["evap_pressure"]), 1.0)
        f_ev_t = st.slider("Température évaporateur (°C)", 30.0, 100.0, float(sp["evap_temperature"]), 0.5)
        f_t1 = st.number_input("Palier cristallisation 1 (°C)", 25.0, 80.0, float(sp["crystallization_temperatures"][0]), 1.0)
        f_t2 = st.number_input("Palier cristallisation 2 (°C)", 15.0, 60.0, float(sp["crystallization_temperatures"][1] if len(sp["crystallization_temperatures"]) > 1 else 30.0), 1.0)
        f_t3 = st.number_input("Palier final cristallisation (°C)", 2.0, 40.0, float(sp["crystallization_temperatures"][-1]), 1.0)
        f_ret = st.slider("Rétention liqueur mère gâteau (%)", 0.0, 25.0, float(sp["cake_water_retention"] * 100.0), 0.5)

        submitted = st.form_submit_button("Enregistrer les modifications", type="primary", width="stretch")
        if submitted:
            try:
                updated_sc = update_scenario(
                    selected_sc,
                    {
                        "feed_flow": float(f_feed),
                        "ro_enabled": bool(f_ro_on),
                        "ro_mode": "target_dry_matter",
                        "ro_dry_matter": float(f_ro_dm / 100.0),
                        "evap_dry_matter": float(f_ev_dm / 100.0),
                        "evap_pressure": float(f_ev_p),
                        "evap_temperature": float(f_ev_t),
                        "crystallization_temperatures": [float(f_t1), float(f_t2), float(f_t3)],
                        "cake_water_retention": float(f_ret / 100.0),
                    },
                )
                # Vérification complète via simulate_process
                run_simulation(updated_sc["parameters"])
                st.session_state["scenarios"][selected_idx] = updated_sc
                st.success(f"Scénario « {selected_name} » mis à jour.")
                st.rerun()
            except Exception as exc:
                st.error(f"Paramètres invalides : {exc}")

    st.markdown("##### Actions sur les scénarios")
    new_name = st.text_input("Nom du nouveau scénario / duplicata :", value=f"{selected_name} (copie)")
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("Dupliquer", width="stretch"):
            if new_name.strip() and new_name.strip() not in scenario_names:
                st.session_state["scenarios"].append(duplicate_scenario(selected_sc, new_name.strip()))
                st.rerun()
            else:
                st.warning("Choisissez un nom unique non vide.")
    with b2:
        if st.button("Créer nominal", width="stretch"):
            if new_name.strip() and new_name.strip() not in scenario_names:
                st.session_state["scenarios"].append(create_scenario(new_name.strip(), get_default_parameters()))
                st.rerun()
            else:
                st.warning("Choisissez un nom unique non vide.")
    with b3:
        if st.button("Supprimer", width="stretch", disabled=len(scenarios) <= 1):
            st.session_state["scenarios"].pop(selected_idx)
            st.rerun()

    if st.button("Charger ce scénario dans le jumeau actif", width="stretch"):
        set_active_params(selected_sc["parameters"])
        st.success(f"Scénario « {selected_name} » chargé comme jumeau actif.")
        st.rerun()

# Simulation de tous les scénarios pour comparaison
comp_rows = []
for sc in st.session_state["scenarios"]:
    try:
        sim_sc = run_simulation(sc["parameters"])
        r = sim_sc["results"]
        comp_rows.append(
            {
                "Scénario": sc["name"],
                "Alim. (kg/h)": round(r["feed_flow_kg_h"], 1),
                "MS OI (%)": round(r["ro_dry_matter_percent"], 1),
                "MS Évap. (%)": round(r["concentrate_dry_matter_percent"], 1),
                "P évap. (kPa)": round(sc["parameters"]["evap_pressure"], 1),
                "T_fin crist. (°C)": round(r["final_temperature_C"], 1),
                "Eau évap. (kg/h)": round(r["evaporated_water_kg_h"], 2),
                "Lactose crist. (kg/h)": round(r["crystallized_lactose_kg_h"], 2),
                "Produit sec (kg/h)": round(r["dry_product_kg_h"], 2),
                "Rendement (%)": round(r["crystallization_yield_percent"], 2),
                "Énergie évap. (kW)": round(r["evaporation_energy_kW"], 2),
                "Énergie spéc. (kWh/kg lac.)": round(
                    r["evaporation_energy_kW"] / r["crystallized_lactose_kg_h"]
                    if r["crystallized_lactose_kg_h"] > 0
                    else 0.0,
                    3,
                ),
            }
        )
    except Exception as exc:
        comp_rows.append({"Scénario": f"{sc['name']} (ERREUR : {exc})"})

df_comp = pd.DataFrame(comp_rows)

with col_comp:
    st.markdown("#### Tableau comparatif des scénarios")
    st.dataframe(df_comp, width="stretch", hide_index=True)

    valid_df = df_comp.dropna(subset=["Rendement (%)"]) if "Rendement (%)" in df_comp.columns else pd.DataFrame()
    if not valid_df.empty:
        fig_bar = go.Figure()
        fig_bar.add_trace(
            go.Bar(
                name="Rendement cristallisation (%)",
                x=valid_df["Scénario"],
                y=valid_df["Rendement (%)"],
                marker_color=NAVY,
            )
        )
        fig_bar.add_trace(
            go.Bar(
                name="Énergie évaporation (kW)",
                x=valid_df["Scénario"],
                y=valid_df["Énergie évap. (kW)"],
                marker_color=GOLD,
                yaxis="y2",
            )
        )
        fig_bar = apply_scientific_layout(
            fig_bar,
            title="Comparaison rendement vs puissance d'évaporation",
            xaxis_title="Scénario",
            yaxis_title="Rendement (%)",
            height=390,
        )
        fig_bar.update_layout(barmode="group")
        style_secondary_yaxis(fig_bar, "Puissance évaporation (kW)", GOLD)
        render_chart_with_download(fig_bar, "scenarios_comparaison_bar", "sc_bar")

        positions = ["top center", "bottom center", "top right", "bottom left"]
        fig_scat = go.Figure(
            data=[
                go.Scatter(
                    x=valid_df["Énergie évap. (kW)"],
                    y=valid_df["Rendement (%)"],
                    mode="markers+text",
                    text=valid_df["Scénario"],
                    textposition=[positions[i % len(positions)] for i in range(len(valid_df))],
                    textfont=dict(color="#F1F5F9", size=11.5),
                    cliponaxis=False,
                    marker=dict(size=14, color=TEAL, line=dict(color=GOLD, width=1.8)),
                    hovertemplate="%{text}<br>Énergie : %{x:.2f} kW<br>Rendement : %{y:.2f} %<extra></extra>",
                )
            ]
        )
        fig_scat = apply_scientific_layout(
            fig_scat,
            title="Positionnement des scénarios (Rendement vs Énergie)",
            xaxis_title="Puissance d'évaporation (kW)",
            yaxis_title="Rendement de cristallisation (%)",
            height=370,
        )
        x_vals = valid_df["Énergie évap. (kW)"].tolist()
        y_vals = valid_df["Rendement (%)"].tolist()
        x_pad = max(5.0, (max(x_vals) - min(x_vals)) * 0.22)
        y_pad = max(2.0, (max(y_vals) - min(y_vals)) * 0.25)
        fig_scat.update_xaxes(range=[min(x_vals) - x_pad, max(x_vals) + x_pad])
        fig_scat.update_yaxes(range=[min(y_vals) - y_pad, min(102.0, max(y_vals) + y_pad)])
        render_chart_with_download(fig_scat, "scenarios_pareto", "sc_scat")

render_export_toolbar(
    extra_sheets={"Comparaison_scenarios": df_comp},
    prefix="scenario_lab_comparaison",
    key_prefix="sc_exp",
)
st.markdown("---")
render_multicriteria_section(get_active_params(), key_prefix="sc_mc")
render_methodology_panel()
