"""
Page 2 – Process Flow : Studio interactif des équipements unitaires & couplage MVR.
"""

from pathlib import Path
import sys

import pandas as pd
import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from GUI.components.charts import (
    build_mvr_comparison_chart,
    build_sankey_flow_chart,
    build_unit_composition_donut,
    render_chart_with_download,
)
from GUI.components.equipment_visuals import (
    render_equipment_schematic_svg,
    render_interactive_pfd_svg,
)
from GUI.components.metrics import (
    render_balance_section,
    render_kpi_card,
    render_methodology_panel,
    render_page_header,
    render_telemetry_strip,
)
from GUI.components.process_diagram import build_process_flow_diagram
from GUI.components.sidebar import render_sidebar
from GUI.components.viewer_3d import render_3d_plant_viewer
from GUI.utils.formatting import fmt_num, streams_to_dataframe
from GUI.utils.mvr import compute_mvr_performance, get_mvr_state, set_mvr_state
from GUI.utils.simulation import get_active_params, set_active_params


st.set_page_config(
    page_title="Process Flow | LactoSim Studio",
    page_icon="🔀",
    layout="wide",
)

sim = render_sidebar()
s = sim["streams"]
r = sim["results"]
p = sim["parameters"]
mvr_cfg = get_mvr_state()
mvr_data = compute_mvr_performance(
    evaporated_water_kg_h=r["evaporated_water_kg_h"],
    evap_pressure_kpa=p["evap_pressure"],
    evap_temp_C=p["evap_temperature"],
    bpe_lactose_C=r["boiling_point_elevation_lactose_C"],
    preheating_kW=r["preheating_energy_kW"],
    vaporization_kW=r["vaporization_energy_kW"],
    delta_t_pinch_C=mvr_cfg["mvr_delta_t_pinch"],
    compressor_efficiency=mvr_cfg["mvr_efficiency"],
    mvr_enabled=mvr_cfg["mvr_enabled"],
)

render_page_header(
    eyebrow="Page 2 · Studio interactif des équipements & MVR",
    title="Process Flow — Visualisation & interactivité inter-équipements",
    subtitle=(
        "Sélectionnez un équipement pour afficher son schéma technique détaillé, piloter ses paramètres "
        "en direct (y compris la boucle MVR de l'évaporateur) et observer la propagation sur toute la chaîne."
    ),
)
render_telemetry_strip(sim, mvr_data)

UNIT_CATALOG = {
    "WHEY": {
        "short": "1. Alimentation",
        "label": "1. Alimentation — Lactosérum brut",
        "function": "Fournir la matière première issue de l'égouttage fromager.",
        "principle": "Cuve tampon agitée contenant eau, lactose dissous, protéines solubles et sels minéraux.",
        "coupling": "Définit la charge totale en lactose et protéines transmise à l'Ultrafiltration (UF) et à toute la ligne.",
        "main_out": ("whey", "Lactosérum brut"),
        "inlets": [],
        "outlets": [("whey", "Lactosérum brut (WHEY)")],
    },
    "UF": {
        "short": "2. Ultrafiltration",
        "label": "2. Ultrafiltration tangentielle (UF)",
        "function": "Séparer sélectivement les protéines sériques à haute valeur ajoutée.",
        "principle": "Filtration membranaire tangentielle : les protéines sont retenues dans le rétentat tandis que l'eau, le lactose et les minéraux traversent vers le perméat.",
        "coupling": "Une rétention protéique élevée purifie le perméat transmis à l'OI et augmente la pureté finale des cristaux.",
        "main_out": ("permeate_uf", "Perméat UF"),
        "inlets": [("whey", "Lactosérum brut (WHEY)")],
        "outlets": [("retentate_uf", "Rétentat UF"), ("permeate_uf", "Perméat UF")],
    },
    "OI": {
        "short": "3. Osmose Inverse",
        "label": "3. Osmose inverse haute pression (OI)",
        "function": "Pré-concentrer le perméat UF à froid avant l'évaporation thermique.",
        "principle": "Membrane dense sous pression osmotique : extrait de l'eau pure sans changement de phase.",
        "coupling": "Chaque kg d'eau retiré par l'OI réduit directement la charge thermique de l'évaporateur et du compresseur MVR.",
        "main_out": ("permeate_ro", "Concentré OI"),
        "inlets": [("permeate_uf", "Perméat UF")],
        "outlets": [("ro_water", "Perméat eau OI"), ("permeate_ro", "Concentré OI")],
    },
    "EVAP": {
        "short": "4. Évaporation + MVR",
        "label": "4. Évaporation sous vide & Boucle MVR",
        "function": "Concentrer la solution jusqu'au taux de matière sèche requis pour la cristallisation, avec recyclage énergétique MVR.",
        "principle": "Ébullition sous vide (basse T_sat) couplée à un compresseur MVR qui recomprime la vapeur d'eau pour réchauffer la calandre.",
        "coupling": "La MS de sortie fixe la sursaturation initiale du cristallisoir ; le mode MVR recycle la chaleur latente de la vapeur.",
        "main_out": ("concentrate", "Concentré évaporateur"),
        "inlets": [("permeate_ro", "Concentré OI")],
        "outlets": [("vapor", "Vapeur d'eau"), ("concentrate", "Concentré (MS cible)")],
    },
    "CRIST": {
        "short": "5. Cristallisation",
        "label": "5. Cristallisation contrôlée",
        "function": "Précipiter sélectivement le lactose dissous sous forme d'α-lactose monohydraté.",
        "principle": "Refroidissement étagé générant une sursaturation contrôlée et déplaçant la mutarotation (β → α).",
        "coupling": "La température finale fixe la solubilité d'équilibre (McLeod, 2007) et détermine la masse de gâteau envoyée en séparation.",
        "main_out": ("cake", "Suspension / Gâteau"),
        "inlets": [("concentrate", "Concentré évaporateur")],
        "outlets": [("cake", "Gâteau humide"), ("mother_liquor", "Liqueur mère")],
    },
    "SEP": {
        "short": "6. Séparation S/L",
        "label": "6. Séparation solide-liquide",
        "function": "Isoler les cristaux d'α-lactose monohydraté de la liqueur mère minérale.",
        "principle": "Centrifugation décanteuse ; une fraction résiduelle de liqueur mère reste piégée dans le gâteau humide.",
        "coupling": "Réduire la rétention de liqueur mère diminue la charge d'eau libre du sécheur et augmente la pureté du produit sec.",
        "main_out": ("cake", "Gâteau humide"),
        "inlets": [("concentrate", "Suspension cristallisée")],
        "outlets": [("cake", "Gâteau humide"), ("mother_liquor", "Liqueur mère")],
    },
    "DRY": {
        "short": "7. Séchage",
        "label": "7. Séchage final à lit fluidisé",
        "function": "Éliminer l'eau libre adsorbée en surface des cristaux sans déshydrater le monohydrate.",
        "principle": "Séchage convectif doux préservant la molécule d'eau structurale de C₁₂H₂₂O₁₁·H₂O.",
        "coupling": "Transforme le gâteau humide issu de la séparation en α-lactose monohydraté commercialisable.",
        "main_out": ("dry_product", "Produit sec final"),
        "inlets": [("cake", "Gâteau humide")],
        "outlets": [("dryer_vapor", "Vapeur sécheur"), ("dry_product", "Produit sec final")],
    },
}

if "pf_selected_unit" not in st.session_state:
    st.session_state["pf_selected_unit"] = "EVAP"

# Barre de sélection rapide par boutons d'équipement
unit_codes = list(UNIT_CATALOG.keys())
btn_cols = st.columns(len(unit_codes))
for idx, code in enumerate(unit_codes):
    with btn_cols[idx]:
        is_active = st.session_state["pf_selected_unit"] == code
        if st.button(
            UNIT_CATALOG[code]["short"],
            key=f"pf_btn_{code}",
            type="primary" if is_active else "secondary",
            width="stretch",
        ):
            st.session_state["pf_selected_unit"] = code
            st.rerun()

selected_code = st.session_state["pf_selected_unit"]
unit = UNIT_CATALOG[selected_code]

# Vue 3D interactive + Schéma PFD SVG haute précision
_UNIT_TO_3D_STAGE = {
    "WHEY": "line",
    "UF": "uf",
    "OI": "ro",
    "EVAP": "evap",
    "CRIST": "cryst",
    "SEP": "sep",
    "DRY": "dry",
}
tab_pfd2d, tab_3d = st.tabs(["Schéma PFD 2D Interactif", "Visualisation 3D Interactive"])
with tab_pfd2d:
    render_interactive_pfd_svg(sim, mvr_data, highlight_unit=selected_code, height=690)
with tab_3d:
    render_3d_plant_viewer(
        sim,
        p,
        mvr_enabled=mvr_cfg["mvr_enabled"],
        height=560,
        initial_stage=_UNIT_TO_3D_STAGE.get(selected_code, "line"),
    )

st.markdown("---")

# Studio de l'équipement sélectionné : Schéma technique + Contrôles interactifs couplés
col_vis, col_ctrl = st.columns([1.35, 1.0])

with col_vis:
    st.markdown(f"### {unit['label']}")
    render_equipment_schematic_svg(selected_code, sim, mvr_data, height=385)
    st.markdown(
        f"""
        <div class="sci-card">
            <div class="sci-card-title">Rôle, principe &amp; couplage procédé</div>
            <p style="margin-bottom:0.45rem;"><b>Fonction :</b> {unit['function']}</p>
            <p class="sci-muted" style="margin-bottom:0.45rem;"><b>Principe :</b> {unit['principle']}</p>
            <p style="margin-bottom:0; color:#2DD4BF; font-size:0.87rem;"><b>Interactivité inter-équipements :</b> {unit['coupling']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_ctrl:
    st.markdown("### Pilotage interactif de l'équipement")
    new_p = get_active_params()
    changed = False

    if selected_code == "WHEY":
        ff = st.number_input("Débit lactosérum (kg/h)", 100.0, 50000.0, float(p["feed_flow"]), 50.0, key="pf_ff")
        ft = st.slider("Température d'entrée (°C)", 4.0, 50.0, float(p["feed_temperature"]), 0.5, key="pf_ft")
        if ff != p["feed_flow"] or ft != p["feed_temperature"]:
            new_p["feed_flow"] = float(ff)
            new_p["feed_temperature"] = float(ft)
            changed = True

    elif selected_code == "UF":
        uf_r = st.slider("Rétention des protéines (%)", 50.0, 100.0, float(p["uf_protein_retention"] * 100.0), 0.5, key="pf_uf")
        if abs(uf_r / 100.0 - p["uf_protein_retention"]) > 1e-6:
            new_p["uf_protein_retention"] = float(uf_r / 100.0)
            changed = True

    elif selected_code == "OI":
        ro_on = st.toggle("Osmose inverse active", value=bool(p["ro_enabled"]), key="pf_ro_on")
        ro_dm = st.slider("Matière sèche cible sortie OI (%)", 6.0, 35.0, float(p["ro_dry_matter"] * 100.0), 0.5, disabled=not ro_on, key="pf_ro_dm")
        if ro_on != p["ro_enabled"] or abs(ro_dm / 100.0 - p["ro_dry_matter"]) > 1e-6:
            new_p["ro_enabled"] = bool(ro_on)
            new_p["ro_mode"] = "target_dry_matter"
            new_p["ro_dry_matter"] = float(ro_dm / 100.0)
            changed = True

    elif selected_code == "EVAP":
        ev_dm = st.slider("Matière sèche cible concentrat (%)", 25.0, 75.0, float(p["evap_dry_matter"] * 100.0), 0.5, key="pf_ev_dm")
        ev_p = st.slider("Pression sous vide (kPa)", 8.0, 101.3, float(p["evap_pressure"]), 1.0, key="pf_ev_p")
        ev_t = st.slider("Température d'ébullition (°C)", 30.0, 98.0, float(p["evap_temperature"]), 0.5, key="pf_ev_t")

        st.markdown("##### Couplage MVR (Recompression Mécanique de Vapeur)")
        mvr_on = st.toggle("Activer la boucle MVR", value=mvr_cfg["mvr_enabled"], key="pf_mvr_on")
        mvr_dt = st.slider("Pincement échangeur calandre ΔT (°C)", 3.0, 15.0, mvr_cfg["mvr_delta_t_pinch"], 0.5, disabled=not mvr_on, key="pf_mvr_dt")
        mvr_eta = st.slider("Rendement isentropique compresseur", 0.50, 0.90, mvr_cfg["mvr_efficiency"], 0.02, disabled=not mvr_on, key="pf_mvr_eta")

        if (
            mvr_on != mvr_cfg["mvr_enabled"]
            or mvr_dt != mvr_cfg["mvr_delta_t_pinch"]
            or mvr_eta != mvr_cfg["mvr_efficiency"]
        ):
            set_mvr_state(mvr_on, mvr_dt, mvr_eta)
            st.rerun()

        if (
            abs(ev_dm / 100.0 - p["evap_dry_matter"]) > 1e-6
            or ev_p != p["evap_pressure"]
            or ev_t != p["evap_temperature"]
        ):
            new_p["evap_dry_matter"] = float(ev_dm / 100.0)
            new_p["evap_pressure"] = float(ev_p)
            new_p["evap_temperature"] = float(ev_t)
            changed = True

    elif selected_code == "CRIST":
        t1 = st.slider("Palier 1 (°C)", 30.0, 75.0, float(p["crystallization_temperatures"][0]), 1.0, key="pf_t1")
        t2 = st.slider("Palier 2 (°C)", 15.0, 50.0, float(p["crystallization_temperatures"][1] if len(p["crystallization_temperatures"]) > 1 else 30.0), 1.0, key="pf_t2")
        t3 = st.slider("Palier final (°C)", 2.0, 35.0, float(p["crystallization_temperatures"][-1]), 1.0, key="pf_t3")
        temps_new = [float(t1), float(t2), float(t3)]
        if temps_new != list(p["crystallization_temperatures"]):
            new_p["crystallization_temperatures"] = temps_new
            changed = True

    elif selected_code == "SEP":
        c_ret = st.slider("Rétention liqueur mère gâteau (%)", 0.0, 25.0, float(p["cake_water_retention"] * 100.0), 0.5, key="pf_ret")
        if abs(c_ret / 100.0 - p["cake_water_retention"]) > 1e-6:
            new_p["cake_water_retention"] = float(c_ret / 100.0)
            changed = True

    else:  # DRY
        inc_dry = st.toggle("Séchage convectif actif", value=bool(p["include_drying"]), key="pf_dry")
        if inc_dry != p["include_drying"]:
            new_p["include_drying"] = bool(inc_dry)
            changed = True

    if changed:
        try:
            set_active_params(new_p)
            st.rerun()
        except Exception as exc:
            st.error(f"Paramètre hors domaine physique : {exc}")

    # KPIs rapides de l'équipement + Donut composition sortie
    main_key, main_lbl = unit["main_out"]
    st.markdown("##### Indicateurs clés en sortie d'unité")
    mk1, mk2 = st.columns(2)
    with mk1:
        render_kpi_card(
            f"Débit {main_lbl}",
            fmt_num(s[main_key].total_flow, 2),
            "kg/h",
            f"MS : {fmt_num(s[main_key].dry_matter_fraction * 100, 1)} %",
            accent="navy",
        )
    with mk2:
        if selected_code == "EVAP" and mvr_data["mvr_enabled"]:
            render_kpi_card(
                "Puissance compresseur MVR",
                fmt_num(mvr_data["compressor_power_kW"], 2),
                "kW él.",
                f"COP = {mvr_data['cop_mvr']:.1f} | Écon. {mvr_data['energy_savings_pct']:.0f}%",
                accent="gold",
            )
        else:
            render_kpi_card(
                "Lactose dans ce flux",
                fmt_num(s[main_key].flows["lactose"], 2),
                "kg/h",
                f"Rendement global : {fmt_num(r['crystallization_yield_percent'], 1)} %",
                accent="success",
            )

    render_chart_with_download(
        build_unit_composition_donut(s[main_key], f"Composition : {main_lbl}"),
        filename=f"composition_{selected_code.lower()}",
        key=f"pf_donut_{selected_code}",
    )

if selected_code == "EVAP":
    st.markdown("### Performance énergétique : Évaporation conventionnelle vs MVR")
    render_chart_with_download(
        build_mvr_comparison_chart(r, mvr_data),
        filename="evap_vs_mvr",
        key="pf_mvr_comp",
    )

# Diagramme de Sankey pleine largeur + Tableaux des flux entrants/sortants
render_chart_with_download(
    build_sankey_flow_chart(sim, mvr_data),
    filename="sankey_procede",
    key="pf_sankey",
)

st.markdown("#### Flux entrants et sortants de l'unité")
unit_stream_dict = {}
for key, _ in unit["inlets"]:
    unit_stream_dict[f"ENTREE_{key}"] = s[key]
for key, _ in unit["outlets"]:
    unit_stream_dict[f"SORTIE_{key}"] = s[key]
df_unit = streams_to_dataframe(unit_stream_dict)
df_unit["Sens"] = ["Entrée" for _ in unit["inlets"]] + ["Sortie" for _ in unit["outlets"]]
cols = ["Sens"] + [c for c in df_unit.columns if c != "Sens"]
st.dataframe(df_unit[cols], width="stretch", hide_index=True)

with st.expander("Exporter le PFD Plotly vectoriel (HTML/PNG)", expanded=False):
    render_chart_with_download(
        build_process_flow_diagram(sim, highlight_unit=selected_code, mvr_data=mvr_data),
        filename=f"pfd_plotly_{selected_code.lower()}",
        key="pf_plotly_export",
    )

render_balance_section(sim, key_prefix="pf")
render_methodology_panel()
