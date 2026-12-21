"""
Composants d'affichage KPI, en-têtes de pages, bandeaux télémétriques,
décision multicritère et boutons d'exportation CSV / Excel.
"""

from typing import Dict, Optional
import pandas as pd
import streamlit as st

from GUI.utils.formatting import (
    balances_to_dataframe,
    streams_to_dataframe,
    to_csv_bytes,
    to_xlsx_bytes,
)


def render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    """Affiche un en-tête de page structuré style studio scientifique."""
    st.markdown(
        f"""
        <div class="page-header">
            <div class="page-header-eyebrow">{eyebrow}</div>
            <div class="page-header-title">{title}</div>
            <p class="page-header-subtitle">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_telemetry_strip(simulation: Dict, mvr_data: Optional[Dict] = None) -> None:
    """Affiche une barre télémétrique compacte des états physiques en temps réel."""
    res = simulation["results"]
    all_bal = all(b["is_balanced"] for b in simulation["balances"].values())
    mvr_on = bool(mvr_data and mvr_data.get("mvr_enabled", False))
    mvr_sav = mvr_data.get("energy_savings_pct", 0.0) if mvr_data else 0.0

    bal_cls = "ok" if all_bal else "warn"
    bal_txt = "Bilans massiques fermés (&lt; 10⁻⁹ kg/h)" if all_bal else "Déséquilibre bilan détecté"
    boil_cls = "ok" if res["is_boiling_feasible"] else "warn"
    boil_txt = f"Ébullition valide (T_sat = {res['water_saturation_temp_C']:.1f} °C)" if res["is_boiling_feasible"] else "T_evap &lt; T_sat eau"
    mvr_cls = "gold" if mvr_on else "cyan"
    mvr_txt = f"MVR actif · -{mvr_sav:.0f} % énergie" if mvr_on else "Évaporation vapeur vive"

    st.markdown(
        f"""
        <div class="telemetry-strip">
            <div class="tele-item"><span class="tele-dot {bal_cls}"></span>{bal_txt}</div>
            <div class="tele-item"><span class="tele-dot {boil_cls}"></span>{boil_txt}</div>
            <div class="tele-item"><span class="tele-dot {mvr_cls}"></span>{mvr_txt}</div>
            <div class="tele-item"><span class="tele-dot cyan"></span>Pureté cristaux : <b style="color:#F1F5F9;">{res['crystal_purity_dry_percent']:.1f} %</b></div>
            <div class="tele-item"><span class="tele-dot gold"></span>Solubilité finale : <b style="color:#F1F5F9;">{res['solubility_kg_kg']:.4f} kg/kg</b></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    unit: str = "",
    subtitle: str = "",
    accent: str = "gold",
) -> None:
    """Affiche une carte KPI avec unité explicite et accent visuel."""
    accent_class = f"kpi-{accent}" if accent in ("navy", "gold", "success", "warning", "danger") else "kpi-gold"
    unit_html = f'<span class="kpi-unit">{unit}</span>' if unit else ""
    sub_html = f'<div class="kpi-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="kpi-card {accent_class}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value-row">
                <span class="kpi-value">{value}</span>
                {unit_html}
            </div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_export_toolbar(
    streams_df: Optional[pd.DataFrame] = None,
    balances_df: Optional[pd.DataFrame] = None,
    extra_sheets: Optional[Dict[str, pd.DataFrame]] = None,
    prefix: str = "lactosim",
    key_prefix: str = "exp",
) -> None:
    """Affiche les boutons d'exportation CSV et Excel (.xlsx)."""
    sheets: Dict[str, pd.DataFrame] = {}
    if streams_df is not None:
        sheets["Courants"] = streams_df
    if balances_df is not None:
        sheets["Bilans_matiere"] = balances_df
    if extra_sheets:
        sheets.update(extra_sheets)

    if not sheets:
        return

    cols = st.columns([1, 1, 2])
    primary_df = next(iter(sheets.values()))

    with cols[0]:
        st.download_button(
            label="Exporter CSV",
            data=to_csv_bytes(primary_df),
            file_name=f"{prefix}.csv",
            mime="text/csv",
            key=f"{key_prefix}_csv",
            width="stretch",
        )
    with cols[1]:
        st.download_button(
            label="Exporter Excel (.xlsx)",
            data=to_xlsx_bytes(sheets),
            file_name=f"{prefix}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"{key_prefix}_xlsx",
            width="stretch",
        )


def render_balance_section(simulation: Dict, key_prefix: str = "bal") -> None:
    """Affiche le tableau détaillé des bilans matière et les exports."""
    st.markdown("#### Vérification automatique des bilans matière")

    streams_df = streams_to_dataframe(simulation["streams"])
    balances_df = balances_to_dataframe(simulation["balances"])

    all_ok = all(b["is_balanced"] for b in simulation["balances"].values())
    if all_ok:
        st.success(
            "Conservation de la masse vérifiée sur toutes les opérations unitaires et sur l'enveloppe globale (erreur < 10⁻⁹ kg/h)."
        )
    else:
        st.error("Attention : au moins un bilan matière présente un déséquilibre.")

    tab1, tab2 = st.tabs(["Bilans par opération et par composant", "Table des courants matière"])
    with tab1:
        st.dataframe(balances_df, width="stretch", hide_index=True)
    with tab2:
        st.dataframe(streams_df, width="stretch", hide_index=True)

    render_export_toolbar(
        streams_df=streams_df,
        balances_df=balances_df,
        prefix=f"{key_prefix}_bilans_courants",
        key_prefix=key_prefix,
    )


def render_methodology_panel() -> None:
    """Affiche les équations scientifiques, hypothèses et limites du modèle."""
    with st.expander("Méthodologie scientifique, équations et limites du modèle", expanded=False):
        st.markdown(
            """
            #### 1. Équations implémentées (issues de `Python/models/`)

            - **Solubilité à l'équilibre du lactose (McLeod, 2007 ; domaine 0–93,5 °C)** :
              $$S_{\\text{tot}}(T) = \\frac{10{,}9109 \\cdot \\exp(0{,}02804 \\cdot T)}{100} \\quad [\\text{kg lactose anhydre / kg eau libre}]$$
            - **Équilibre de mutarotation (Roetman & Buma, 1974)** :
              $$K_m(T) = \\frac{[\\beta]}{[\\alpha]} = 1{,}64 - 0{,}0027 \\cdot T$$
            - **Cristallisation en α-lactose monohydraté** ($\\alpha_w = M_{\\text{H}_2\\text{O}} / M_{\\text{lac,anh}} = 18{,}015 / 342{,}30 \\approx 0{,}052629$) :
              $$m_{\\text{cryst,anh}} = \\frac{m_{\\text{lac},0} - S(T)\\,m_{\\text{eau},0}}{1 - \\alpha_w S(T)}$$
              L'eau incorporée dans le réseau cristallin est soustraite de l'eau libre restante.
            - **Évaporation sous vide** :
              - Température de saturation de l'eau pure $T_{\\text{sat}}(P)$ par inversion de l'équation d'**Antoine (NIST)**.
              - Chaleur latente $h_{fg}(T_{\\text{sat}})$ par ajustement quadratique sur **IAPWS-IF97** (0–100 °C).
              - Capacités thermiques $C_p(T)$ selon **Choi & Okos (1986)** ; énergie totale = préchauffage + vaporisation (kW).
              - Élévation du point d'ébullition (EPE) ébullioscopique idéale : $\\Delta T_b = K_b \\cdot m$ ($K_b = 0{,}512$ K·kg/mol).

            #### 2. Distinction valeurs imposées vs valeurs calculées

            - **Paramètres imposés** : débit et composition du lactosérum, rétention UF (98 %), cible MS OI/évaporateur, pression/température d'évaporation, paliers de cristallisation, fraction de liqueur mère retenue dans le gâteau (5 %).
            - **Grandeurs calculées** : débits et compositions de tous les courants intermédiaires et finaux, $T_{\\text{sat}}$, $h_{fg}$, $C_p$, EPE, puissance thermique, solubilité, sursaturation, cristaux monohydratés, rendement et pureté.

            #### 3. Modèles provisoires, hypothèses et données expérimentales manquantes

            - **Pas de cinétique de nucléation ni de croissance cristalline** : le temps de cristallisation et la vitesse d'agitation sont des paramètres opératoires informatifs ; le solveur calcule l'équilibre thermodynamique final.
            - **Effet matrice négligé sur la solubilité** : la corrélation de McLeod est établie dans l'eau pure ; l'influence des sels minéraux et protéines résiduelles sur la solubilité n'est pas modélisée.
            - **EPE minérale indicative** : faute de spéciation ionique complète (Ca, K, Na, Cl, phosphate, citrate), la contribution des minéraux à l'EPE repose sur une masse molaire moyenne et un facteur de van 't Hoff estimés.
            - **Énergie auxiliaire non incluse** : pompes UF/OI, agitation, centrifugation, sécheur et pertes thermiques ne sont pas comptabilisés.
            """
        )
        st.page_link(
            "pages/8_Documentation.py",
            label="Consulter le formulaire complet, les courbes de validation et les références →",
            icon="📘",
            width="stretch",
        )


def render_multicriteria_section(active_params: Dict, key_prefix: str = "mc") -> None:
    """
    Affiche la matrice de décision multicritère interactive :
    sliders de pondération + 4 cartes classées cohérentes avec la charte sombre.
    """
    from Python.models.multicriteria import WEIGHT_PRESETS, evaluate_multicriteria
    from GUI.utils.simulation import set_active_params

    st.markdown("### Pondération de vos critères de décision")
    st.caption("Le score global (/100) est recalculé dynamiquement pour chaque filière de valorisation du lactosérum.")

    preset_cols = st.columns([1.1, 1.4, 1.3, 2.2])
    default_w = WEIGHT_PRESETS["Équilibré"]
    if f"{key_prefix}_w_yield" not in st.session_state:
        st.session_state[f"{key_prefix}_w_yield"] = int(default_w["yield_purity"])
        st.session_state[f"{key_prefix}_w_energy"] = int(default_w["energy_sobriety"])
        st.session_state[f"{key_prefix}_w_coprod"] = int(default_w["coproduct_recovery"])
        st.session_state[f"{key_prefix}_w_simp"] = int(default_w["simplicity"])

    for col, preset_name in zip(preset_cols[:3], WEIGHT_PRESETS.keys()):
        with col:
            if st.button(preset_name, key=f"{key_prefix}_pre_{preset_name}", width="stretch"):
                p = WEIGHT_PRESETS[preset_name]
                st.session_state[f"{key_prefix}_w_yield"] = int(p["yield_purity"])
                st.session_state[f"{key_prefix}_w_energy"] = int(p["energy_sobriety"])
                st.session_state[f"{key_prefix}_w_coprod"] = int(p["coproduct_recovery"])
                st.session_state[f"{key_prefix}_w_simp"] = int(p["simplicity"])
                st.rerun()

    w_cols = st.columns(4)
    with w_cols[0]:
        w_yield = st.slider("Rendement & pureté (%)", 0, 100, key=f"{key_prefix}_w_yield")
    with w_cols[1]:
        w_energy = st.slider("Sobriété énergétique (%)", 0, 100, key=f"{key_prefix}_w_energy")
    with w_cols[2]:
        w_coprod = st.slider("Valorisation WPC & eau (%)", 0, 100, key=f"{key_prefix}_w_coprod")
    with w_cols[3]:
        w_simp = st.slider("Simplicité opératoire (%)", 0, 100, key=f"{key_prefix}_w_simp")

    weights = {
        "yield_purity": float(w_yield),
        "energy_sobriety": float(w_energy),
        "coproduct_recovery": float(w_coprod),
        "simplicity": float(w_simp),
    }
    ranked = evaluate_multicriteria(active_params, weights)

    rank_cols = st.columns(4, gap="medium")

    for col, item in zip(rank_cols, ranked):
        rank = item["rank"]
        card_cls = f"mc-card-rank{rank}"
        badge_txt = "★ RECOMMANDÉE #1" if rank == 1 else f"Rang #{rank}"
        badge_cls = f"mc-rank-{rank}"
        tags_html = "".join(f'<span class="mc-tag">{t}</span>' for t in item["tags"])
        kpis = item["kpis"]
        score_pct = max(0.0, min(100.0, float(item["score"])))

        with col:
            st.markdown(
                f"""
                <div class="mc-card {card_cls}">
                    <div>
                        <div class="mc-top-row">
                            <span class="mc-rank-badge {badge_cls}">{badge_txt}</span>
                            <div>
                                <span class="mc-score">{item['score']:.1f}</span>
                                <span class="mc-score-denom">/100</span>
                            </div>
                        </div>
                        <div class="mc-bar-track"><div class="mc-bar-fill" style="width:{score_pct:.1f}%;"></div></div>
                        <div class="mc-title">{item['name']}</div>
                        <div class="mc-desc">{item['description']}</div>
                        <div class="mc-tags">{tags_html}</div>
                    </div>
                    <div class="mc-kpi-box">
                        <div><b>Lactose sec</b><br/><span class="mc-kpi-val">{kpis['dry_lactose_kg_h']:.1f} kg/h</span></div>
                        <div><b>Rendement</b><br/><span class="mc-kpi-val">{kpis['yield_pct']:.1f} %</span></div>
                        <div><b>Énergie évap.</b><br/><span class="mc-kpi-val">{kpis['evap_kw']:.1f} kW</span></div>
                        <div><b>Pureté sec</b><br/><span class="mc-kpi-val">{kpis['purity_pct']:.1f} %</span></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height:0.45rem;'></div>", unsafe_allow_html=True)
            if not item["is_current"]:
                if st.button(
                    "Appliquer au simulateur →",
                    key=f"{key_prefix}_apply_{item['id']}",
                    width="stretch",
                ):
                    set_active_params(item["parameters"])
                    st.rerun()
            else:
                st.button(
                    "Configuration active",
                    key=f"{key_prefix}_active_{item['id']}",
                    disabled=True,
                    width="stretch",
                )
