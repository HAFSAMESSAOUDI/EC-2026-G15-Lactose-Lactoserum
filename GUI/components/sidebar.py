"""
Barre latérale professionnelle et chargement du CSS personnalisé.
"""

from pathlib import Path
import streamlit as st

from GUI.utils.formatting import fmt_num
from GUI.utils.mvr import get_mvr_state
from GUI.utils.simulation import (
    get_active_params,
    init_session_state,
    reset_active_params,
    run_simulation,
)


_CSS_PATH = Path(__file__).resolve().parents[1] / "assets" / "style.css"


def load_custom_css() -> None:
    """Injecte la feuille de style CSS personnalisée dans la page."""
    if _CSS_PATH.exists():
        css = _CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_sidebar() -> dict:
    """
    Affiche la barre latérale industrielle commune à toutes les pages
    et retourne la simulation active.
    """
    load_custom_css()
    init_session_state()

    params = get_active_params()
    sim = run_simulation(params)
    res = sim["results"]
    mvr_cfg = get_mvr_state()
    all_bal = all(b["is_balanced"] for b in sim["balances"].values())

    with st.sidebar:
        st.markdown(
            """
            <div style="padding: 0.5rem 0 0.9rem 0; border-bottom: 1px solid rgba(148,163,184,0.16);">
                <div style="font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.12em; color: #E2B76A; font-weight: 700;">
                    Génie des Procédés Laitiers
                </div>
                <div style="font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.24rem; font-weight: 800; color: #F1F5F9; margin-top: 0.25rem; line-height: 1.2;">
                    LactoSim Studio
                </div>
                <div style="font-size: 0.77rem; color: #94A3B8; margin-top: 0.25rem; line-height: 1.35;">
                    Jumeau numérique · α-Lactose monohydraté
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("### État du jumeau actif")
        bal_badge = (
            '<span class="status-pill status-ok">● Bilans fermés (0 kg/h)</span>'
            if all_bal
            else '<span class="status-pill status-err">● Bilan déséquilibré</span>'
        )
        boil_badge = (
            '<span class="status-pill status-ok">● Ébullition OK</span>'
            if res["is_boiling_feasible"]
            else '<span class="status-pill status-warn">● T &lt; T_sat</span>'
        )
        mvr_badge = (
            '<span class="status-pill status-gold">⚡ MVR Actif</span>'
            if mvr_cfg["mvr_enabled"]
            else '<span class="status-pill" style="background:rgba(148,163,184,0.14);color:#94A3B8;border:1px solid rgba(148,163,184,0.28);">○ MVR Veille</span>'
        )
        st.markdown(
            f"<div style='display:flex;flex-wrap:wrap;gap:0.35rem;'>{bal_badge}{boil_badge}{mvr_badge}</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            f"""
            <div style="margin-top: 0.85rem; padding: 0.72rem 0.82rem; border-radius: 10px;
                        background: rgba(15, 29, 48, 0.72); border: 1px solid rgba(148, 163, 184, 0.16);
                        font-size: 0.8rem; color: #CBD5E1; line-height: 1.72;">
                <div style="display:flex;justify-content:space-between;"><span>Alimentation</span><b style="color:#F1F5F9;font-family:'JetBrains Mono',monospace;">{fmt_num(res['feed_flow_kg_h'], 1)} kg/h</b></div>
                <div style="display:flex;justify-content:space-between;"><span>MS Concentré</span><b style="color:#E2B76A;font-family:'JetBrains Mono',monospace;">{fmt_num(res['concentrate_dry_matter_percent'], 1)} %</b></div>
                <div style="display:flex;justify-content:space-between;"><span>Pression évap.</span><b style="color:#38BDF8;font-family:'JetBrains Mono',monospace;">{fmt_num(params['evap_pressure'], 1)} kPa</b></div>
                <div style="display:flex;justify-content:space-between;"><span>T finale crist.</span><b style="color:#2DD4BF;font-family:'JetBrains Mono',monospace;">{fmt_num(res['final_temperature_C'], 1)} °C</b></div>
                <div style="display:flex;justify-content:space-between;"><span>Rendement crist.</span><b style="color:#34D399;font-family:'JetBrains Mono',monospace;">{fmt_num(res['crystallization_yield_percent'], 2)} %</b></div>
                <div style="display:flex;justify-content:space-between;"><span>Énergie évap.</span><b style="color:#FB923C;font-family:'JetBrains Mono',monospace;">{fmt_num(res['evaporation_energy_kW'], 2)} kW</b></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("---")
        if st.button("Réinitialiser aux valeurs nominales", width="stretch", key="sidebar_reset_btn"):
            reset_active_params()
            st.rerun()

        st.markdown(
            """
            <div style="margin-top: 1rem; font-size: 0.74rem; color: #94A3B8; line-height: 1.5; margin-bottom: 0.45rem;">
                <b style="color:#CBD5E1;">Modèles scientifiques :</b><br/>
                • Solubilité : McLeod (2007)<br/>
                • Mutarotation : Roetman &amp; Buma (1974)<br/>
                • Cp(T) : Choi &amp; Okos (1986)<br/>
                • Vapeur : Antoine (NIST) &amp; IAPWS-IF97
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link(
            "pages/8_Documentation.py",
            label="Documentation & équations",
            icon="📘",
            width="stretch",
        )

    return sim
