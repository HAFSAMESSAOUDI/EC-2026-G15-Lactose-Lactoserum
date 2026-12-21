"""
Schéma vectoriel exportable (Plotly) du procédé industriel complet affichant
les opérations unitaires alignées sur deux rangées, les débits massiques calculés,
les flux auxiliaires et la boucle optionnelle MVR.
"""

from typing import Dict, Optional
import plotly.graph_objects as go


BG_DARK = "#0A1524"
CARD_BG = "#112236"
CARD_HL = "#1A2E47"
TXT_MAIN = "#F1F5F9"
TXT_MUTED = "#94A3B8"
GOLD = "#E2B76A"
CYAN = "#38BDF8"
TEAL = "#2DD4BF"
AMBER = "#FB923C"
EMERALD = "#34D399"


def build_process_flow_diagram(
    simulation: Dict,
    highlight_unit: str = "",
    mvr_data: Optional[Dict] = None,
) -> go.Figure:
    """
    Construit un schéma de procédé (PFD) Plotly aligné sur 2 rangées sans aucun
    chevauchement, prêt pour l'export vectoriel HTML / PNG.
    """
    s = simulation["streams"]
    r = simulation["results"]
    p = simulation["parameters"]
    mvr_on = bool(mvr_data and mvr_data.get("mvr_enabled", False))

    col_x = [2.0, 5.3, 8.6, 11.9]
    y1, y2 = 5.5, 1.5
    box_hw = 1.12
    box_hh = 0.62

    t_cryst = "→".join(f"{t:.0f}" for t in p["crystallization_temperatures"])
    nodes = [
        ("WHEY", col_x[0], y1, "01 · Lactosérum", f"{s['whey'].total_flow:.1f} kg/h<br>{s['whey'].dry_matter_fraction*100:.1f}% MS", GOLD),
        ("UF", col_x[1], y1, "02 · Ultrafiltration", f"Rét. prot. {p['uf_protein_retention']*100:.0f}%<br>Perm. {s['permeate_uf'].total_flow:.1f} kg/h", TEAL),
        ("OI", col_x[2], y1, "03 · Osmose inverse", f"{'Active' if p['ro_enabled'] else 'Bypass'}<br>{r['ro_dry_matter_percent']:.1f}% MS", CYAN),
        ("EVAP", col_x[3], y1, "04 · Évaporation" + (" + MVR" if mvr_on else ""), f"{p['evap_temperature']:.1f} °C | {p['evap_pressure']:.0f} kPa<br>{r['evaporation_energy_kW']:.1f} kW", AMBER if mvr_on else GOLD),
        ("CRIST", col_x[0], y2, "05 · Cristallisation", f"{t_cryst} °C<br>Rend. {r['crystallization_yield_percent']:.1f}%", GOLD),
        ("SEP", col_x[1], y2, "06 · Séparation S/L", f"Rét. {p['cake_water_retention']*100:.1f}% LM<br>Gâteau {s['cake'].total_flow:.1f} kg/h", CYAN),
        ("DRY", col_x[2], y2, "07 · Séchage doux", f"{'Actif' if p['include_drying'] else 'Inactif'}<br>Prod. {s['dry_product'].total_flow:.2f} kg/h", EMERALD),
        ("PROD", col_x[3], y2, "Produit Final", f"α-Lactose monohyd.<br><b>{s['dry_product'].total_flow:.2f} kg/h</b>", EMERALD),
    ]

    aux_hw = 1.18
    aux_hh = 0.40
    aux_nodes = [
        ("RET_UF", col_x[1], 3.72, "Rétentat UF (WPC)", f"{s['retentate_uf'].total_flow:.2f} kg/h prot.", TEAL),
        ("EAU_OI", col_x[2], 3.72, "Perméat eau OI", f"{s['ro_water'].total_flow:.1f} kg/h eau", CYAN),
        ("LM", col_x[1], -0.08, "Liqueur mère", f"{s['mother_liquor'].total_flow:.2f} kg/h", AMBER),
        ("VAP_SEC", col_x[2], -0.08, "Buées sécheur", f"{s['dryer_vapor'].total_flow:.2f} kg/h eau", TXT_MUTED),
    ]

    if mvr_on and mvr_data:
        aux_nodes.append(
            ("MVR", col_x[3], 7.15, "Compresseur MVR", f"W={mvr_data['compressor_power_kW']:.1f} kW | COP={mvr_data['cop_mvr']:.1f}", AMBER)
        )
    else:
        aux_nodes.append(
            ("VAP", col_x[3], 7.15, "Vapeur → Condenseur", f"{s['vapor'].total_flow:.1f} kg/h eau", GOLD)
        )

    fig = go.Figure()

    # Flèches horizontales Rangée 1 et Rangée 2
    horiz_flows = [
        (col_x[0], col_x[1], y1, f"{s['whey'].total_flow:.1f}", GOLD),
        (col_x[1], col_x[2], y1, f"{s['permeate_uf'].total_flow:.1f}", CYAN),
        (col_x[2], col_x[3], y1, f"{s['permeate_ro'].total_flow:.1f}", CYAN),
        (col_x[0], col_x[1], y2, f"{s['concentrate'].total_flow:.1f}", GOLD),
        (col_x[1], col_x[2], y2, f"{s['cake'].total_flow:.1f}", TEAL),
        (col_x[2], col_x[3], y2, f"{s['dry_product'].total_flow:.2f}", EMERALD),
    ]
    for x0, x1, y_row, flow_lbl, col in horiz_flows:
        fig.add_annotation(
            x=x1 - box_hw - 0.04,
            y=y_row,
            ax=x0 + box_hw + 0.04,
            ay=y_row,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=3,
            arrowsize=1.1,
            arrowwidth=2.2,
            arrowcolor=col,
        )
        fig.add_annotation(
            x=0.5 * (x0 + x1),
            y=y_row + 0.36,
            text=f"<b>{flow_lbl}</b><br>kg/h",
            showarrow=False,
            font=dict(size=9.5, color=TXT_MAIN),
            bgcolor=BG_DARK,
        )

    # Descente orthogonale EVAP -> CRIST dans le couloir dégagé y = 2.72
    y_corr = 2.72
    fig.add_shape(
        type="path",
        path=f"M {col_x[3]} {y1 - box_hh} L {col_x[3]} {y_corr} L {col_x[0]} {y_corr} L {col_x[0]} {y2 + box_hh + 0.14}",
        line=dict(color=GOLD, width=2.4),
    )
    fig.add_annotation(
        x=col_x[0],
        y=y2 + box_hh + 0.03,
        ax=col_x[0],
        ay=y2 + box_hh + 0.22,
        xref="x",
        yref="y",
        axref="x",
        ayref="y",
        showarrow=True,
        arrowhead=3,
        arrowsize=1.1,
        arrowwidth=2.4,
        arrowcolor=GOLD,
    )
    fig.add_annotation(
        x=0.5 * (col_x[1] + col_x[2]),
        y=y_corr,
        text=f"<b>Concentré : {s['concentrate'].total_flow:.1f} kg/h ({r['concentrate_dry_matter_percent']:.1f}% MS)</b>",
        showarrow=False,
        font=dict(size=10, color=GOLD),
        bgcolor="#18273B",
        bordercolor=GOLD,
        borderwidth=1,
        borderpad=5,
    )

    # Flèches auxiliaires
    aux_arrows = [
        (col_x[1], y1 - box_hh - 0.03, col_x[1], 3.72 + aux_hh + 0.03, TEAL),
        (col_x[2], y1 - box_hh - 0.03, col_x[2], 3.72 + aux_hh + 0.03, CYAN),
        (col_x[1], y2 - box_hh - 0.03, col_x[1], -0.08 + aux_hh + 0.03, AMBER),
        (col_x[2], y2 - box_hh - 0.03, col_x[2], -0.08 + aux_hh + 0.03, TXT_MUTED),
    ]
    if mvr_on:
        aux_arrows.append((col_x[3] - 0.35, y1 + box_hh + 0.03, col_x[3] - 0.35, 7.15 - aux_hh - 0.03, AMBER))
        aux_arrows.append((col_x[3] + 0.35, 7.15 - aux_hh - 0.03, col_x[3] + 0.35, y1 + box_hh + 0.03, AMBER))
    else:
        aux_arrows.append((col_x[3], y1 + box_hh + 0.03, col_x[3], 7.15 - aux_hh - 0.03, GOLD))

    for x0, y0, x1, y1_a, col in aux_arrows:
        fig.add_annotation(
            x=x1,
            y=y1_a,
            ax=x0,
            ay=y0,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=2,
            arrowsize=1.0,
            arrowwidth=1.9,
            arrowcolor=col,
        )

    # Boîtes principales
    for code, x, y, title, sub, col in nodes:
        is_hl = code == highlight_unit
        fill = CARD_HL if is_hl else CARD_BG
        border = GOLD if is_hl else col
        width = 2.8 if is_hl else 1.6
        fig.add_shape(
            type="rect",
            x0=x - box_hw,
            y0=y - box_hh,
            x1=x + box_hw,
            y1=y + box_hh,
            fillcolor=fill,
            line=dict(color=border, width=width),
        )
        fig.add_annotation(
            x=x,
            y=y + 0.25,
            text=f"<b>{title}</b>",
            showarrow=False,
            font=dict(size=11, color=TXT_MAIN),
        )
        fig.add_annotation(
            x=x,
            y=y - 0.16,
            text=sub,
            showarrow=False,
            font=dict(size=9.5, color=TXT_MUTED),
        )

    # Boîtes auxiliaires
    for _, x, y, title, sub, col in aux_nodes:
        fig.add_shape(
            type="rect",
            x0=x - aux_hw,
            y0=y - aux_hh,
            x1=x + aux_hw,
            y1=y + aux_hh,
            fillcolor="#132236",
            line=dict(color=col, width=1.4, dash="solid" if col == AMBER else "dot"),
        )
        fig.add_annotation(
            x=x,
            y=y + 0.13,
            text=f"<b>{title}</b>",
            showarrow=False,
            font=dict(size=10, color=col),
        )
        fig.add_annotation(
            x=x,
            y=y - 0.14,
            text=sub,
            showarrow=False,
            font=dict(size=9, color=TXT_MAIN),
        )

    fig.update_xaxes(visible=False, range=[0.3, 13.6])
    fig.update_yaxes(visible=False, range=[-0.75, 7.85])
    fig.update_layout(
        title=dict(
            text="<b>Schéma global du procédé de valorisation du lactosérum (PFD)</b>",
            font=dict(size=15, color=TXT_MAIN, family="Inter, Segoe UI, sans-serif"),
        ),
        height=600,
        margin=dict(l=14, r=14, t=50, b=14),
        paper_bgcolor=BG_DARK,
        plot_bgcolor=BG_DARK,
    )
    return fig
