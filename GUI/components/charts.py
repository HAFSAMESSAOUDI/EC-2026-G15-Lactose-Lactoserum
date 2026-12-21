"""
Graphiques Plotly interactifs avec thème industriel sombre haute lisibilité
(Saphir & Or Champagne), zéro collision titre/légende et exportation HTML / PNG.
"""

from typing import Dict, List, Sequence
import plotly.graph_objects as go
import streamlit as st

from GUI.utils.formatting import fig_to_html_bytes


# Couleurs exportées (compatibles avec toutes les pages) — contraste élevé sur fond sombre
NAVY = "#38BDF8"       # Cyan précision (courbe principale)
NAVY_MID = "#60A5FA"   # Bleu acier clair
GOLD = "#E2B76A"       # Or champagne
TEAL = "#2DD4BF"       # Émeraude / sarcelle lumineuse
RUST = "#FB923C"       # Ambre cuivré
GREY = "#94A3B8"       # Gris ardoise lisible
SAND = "#1E293B"
TXT_MAIN = "#F1F5F9"
TXT_MUTED = "#94A3B8"
CARD_BG = "#0F1D2E"
GRID_DARK = "rgba(148, 163, 184, 0.14)"


def apply_scientific_layout(
    fig: go.Figure,
    title: str = "",
    xaxis_title: str = "",
    yaxis_title: str = "",
    height: int = 460,
) -> go.Figure:
    """Applique la charte graphique sombre studio haute lisibilité à toute figure Plotly."""
    fig.update_layout(
        title=dict(
            text=f"<b>{title}</b>" if title else "",
            font=dict(size=16, color=TXT_MAIN, family="Inter, Segoe UI, sans-serif"),
            x=0.01,
            xanchor="left",
            y=0.96,
        ),
        xaxis_title=dict(text=f"<b>{xaxis_title}</b>" if xaxis_title else "", font=dict(size=12.5, color=TXT_MUTED)),
        yaxis_title=dict(text=f"<b>{yaxis_title}</b>" if yaxis_title else "", font=dict(size=12.5, color=TXT_MUTED)),
        height=height,
        margin=dict(l=65, r=42, t=88, b=58),
        paper_bgcolor=CARD_BG,
        plot_bgcolor=CARD_BG,
        font=dict(color=TXT_MAIN, size=12.5, family="Inter, Segoe UI, sans-serif"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=11.5, color=TXT_MAIN),
            bgcolor="rgba(10, 21, 36, 0.85)",
            bordercolor="rgba(148, 163, 184, 0.22)",
            borderwidth=1,
        ),
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor="#0B1626",
            bordercolor=GOLD,
            font=dict(color=TXT_MAIN, size=12, family="Inter, Segoe UI, sans-serif"),
        ),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor=GRID_DARK,
        griddash="dot",
        linecolor="rgba(148, 163, 184, 0.28)",
        linewidth=1.1,
        tickfont=dict(size=11.5, color=TXT_MAIN),
        zeroline=False,
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor=GRID_DARK,
        griddash="dot",
        linecolor="rgba(148, 163, 184, 0.28)",
        linewidth=1.1,
        tickfont=dict(size=11.5, color=TXT_MAIN),
        zeroline=False,
    )
    return fig


def style_secondary_yaxis(fig: go.Figure, title: str, color: str = GOLD) -> go.Figure:
    """Style proprement l'axe Y droit secondaire sur fond sombre."""
    fig.update_layout(
        margin=dict(r=68),
        yaxis2=dict(
            title=dict(text=f"<b>{title}</b>", font=dict(size=12.5, color=color)),
            tickfont=dict(size=11.5, color=color),
            overlaying="y",
            side="right",
            showgrid=False,
            zeroline=False,
            linecolor="rgba(148, 163, 184, 0.28)",
        ),
    )
    return fig


def render_chart_with_download(
    fig: go.Figure,
    filename: str,
    key: str,
) -> None:
    """Affiche un graphique Plotly encadré avec exportation HTML et PNG haute résolution."""
    config = {
        "displaylogo": False,
        "toImageButtonOptions": {
            "format": "png",
            "filename": filename,
            "height": 640,
            "width": 1100,
            "scale": 2,
        },
    }
    st.plotly_chart(fig, width="stretch", config=config, key=f"plt_{key}")
    st.download_button(
        label="Exporter le graphique (HTML interactif)",
        data=fig_to_html_bytes(fig),
        file_name=f"{filename}.html",
        mime="text/html",
        key=f"dl_{key}",
    )


def build_mass_distribution_chart(simulation: Dict) -> go.Figure:
    """Graphique empilé des débits par composant le long des courants clés."""
    stream_keys = [
        ("whey", "Lactosérum"),
        ("permeate_uf", "Perméat UF"),
        ("permeate_ro", "Concentré OI"),
        ("concentrate", "Concentré Évap."),
        ("cake", "Gâteau humide"),
        ("dry_product", "Produit sec"),
        ("mother_liquor", "Liqueur mère"),
    ]
    streams = simulation["streams"]
    labels = [lbl for _, lbl in stream_keys]

    fig = go.Figure()
    comp_styles = [
        ("eau", "Eau", NAVY),
        ("lactose", "Lactose anhydre", GOLD),
        ("proteines", "Protéines", TEAL),
        ("mineraux", "Minéraux", RUST),
    ]
    for comp, name, color in comp_styles:
        fig.add_trace(
            go.Bar(
                name=name,
                x=labels,
                y=[streams[k].flows[comp] for k, _ in stream_keys],
                marker_color=color,
                marker_line_width=0,
            )
        )

    fig.update_layout(barmode="stack")
    return apply_scientific_layout(
        fig,
        title="Répartition des débits massiques le long du procédé",
        xaxis_title="Courants du procédé",
        yaxis_title="Débit massique (kg/h)",
        height=460,
    )


def build_energy_breakdown_chart(results: Dict) -> go.Figure:
    """Répartition des puissances thermiques de l'étape d'évaporation."""
    labels = ["Préchauffage sensible", "Vaporisation latente", "Total évaporation"]
    values = [
        results["preheating_energy_kW"],
        results["vaporization_energy_kW"],
        results["evaporation_energy_kW"],
    ]
    colors = [GOLD, NAVY, TEAL]

    fig = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=values,
                marker_color=colors,
                text=[f"{v:.2f} kW" for v in values],
                textposition="outside",
                textfont=dict(color=TXT_MAIN, size=12),
                cliponaxis=False,
            )
        ]
    )
    fig = apply_scientific_layout(
        fig,
        title="Bilan thermique de l'évaporateur sous vide",
        xaxis_title="Poste énergétique",
        yaxis_title="Puissance thermique (kW)",
        height=370,
    )
    max_v = max(values) if values else 10.0
    fig.update_yaxes(range=[0, max_v * 1.18])
    return fig


def build_solubility_curve_chart(
    temps: Sequence[float],
    sol_total: Sequence[float],
    sol_alpha: Sequence[float],
    sol_beta: Sequence[float],
    exp_temps: Sequence[float],
    exp_vals: Sequence[float],
    operating_temp: float,
    operating_conc: float,
) -> go.Figure:
    """Courbe de solubilité (McLeod 2007) avec zones de sursaturation et point opératoire."""
    fig = go.Figure()
    max_y = max(max(sol_total), operating_conc) * 1.18
    fig.add_trace(
        go.Scatter(
            x=temps,
            y=sol_total,
            mode="lines",
            name="Solubilité totale (McLeod, 2007)",
            line=dict(color=NAVY, width=3),
            fill="tozeroy",
            fillcolor="rgba(45, 212, 191, 0.12)",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=list(temps) + list(reversed(temps)),
            y=list(sol_total) + [max_y] * len(temps),
            fill="toself",
            fillcolor="rgba(226, 183, 106, 0.10)",
            line=dict(color="rgba(255,255,255,0)"),
            name="Domaine sursaturé",
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=temps,
            y=sol_alpha,
            mode="lines",
            name="Anomère α",
            line=dict(color=TEAL, width=2, dash="dash"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=temps,
            y=sol_beta,
            mode="lines",
            name="Anomère β",
            line=dict(color=GOLD, width=2, dash="dot"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=exp_temps,
            y=exp_vals,
            mode="markers",
            name="Données Whittier/Hudson",
            marker=dict(color=RUST, size=8, symbol="diamond"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[operating_temp],
            y=[operating_conc],
            mode="markers",
            name="Point concentrat (C₀, T_finale)",
            marker=dict(color=GOLD, size=14, line=dict(color="#08111E", width=2)),
        )
    )
    return apply_scientific_layout(
        fig,
        title="Équilibre solide-liquide du lactose dans l'eau",
        xaxis_title="Température (°C)",
        yaxis_title="Solubilité / Concentration (kg lactose / kg eau)",
        height=420,
    )


def build_multistage_cryst_chart(stages: List[Dict]) -> go.Figure:
    """Évolution de la masse cristallisée cumulée et du rendement par palier."""
    temps = [f"Palier {s['stage']} ({s['temperature_C']:.1f} °C)" for s in stages]
    cum_cryst = [s["cumulative_crystallized_kg"] for s in stages]
    dissolved = [s["dissolved_lactose_kg"] for s in stages]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Lactose cristallisé cumulé (kg/h)",
            x=temps,
            y=cum_cryst,
            marker_color=NAVY,
            text=[f"{v:.2f}" for v in cum_cryst],
            textposition="inside",
            insidetextfont=dict(color="#08111E", size=12, family="Inter, sans-serif"),
        )
    )
    fig.add_trace(
        go.Bar(
            name="Lactose restant dissous (kg/h)",
            x=temps,
            y=dissolved,
            marker_color=GOLD,
            text=[f"{v:.2f}" for v in dissolved],
            textposition="inside",
            insidetextfont=dict(color="#08111E", size=12, family="Inter, sans-serif"),
        )
    )
    fig.update_layout(barmode="stack")
    return apply_scientific_layout(
        fig,
        title="Répartition lactose cristallisé / dissous par palier",
        xaxis_title="Palier de refroidissement",
        yaxis_title="Débit massique de lactose anhydre (kg/h)",
        height=390,
    )


def build_sankey_flow_chart(simulation: Dict, mvr_data: Dict = None) -> go.Figure:
    """
    Diagramme de Sankey interactif haute lisibilité des débits massiques (kg/h)
    à travers les 7 opérations unitaires et co-produits.
    """
    s = simulation["streams"]
    mvr_on = bool(mvr_data and mvr_data.get("mvr_enabled", False))

    labels = [
        f"Lactosérum brut ({s['whey'].total_flow:.1f})",                # 0
        "Ultrafiltration",                                              # 1
        f"Rétentat WPC ({s['retentate_uf'].total_flow:.2f})",           # 2
        "Osmose Inverse",                                               # 3
        f"Eau pure OI ({s['ro_water'].total_flow:.1f})",                # 4
        "Évaporation",                                                  # 5
        f"{'Vapeur MVR' if mvr_on else 'Vapeur évap.'} ({s['vapor'].total_flow:.1f})",  # 6
        "Cristallisation",                                              # 7
        "Séparation S/L",                                               # 8
        f"Liqueur mère ({s['mother_liquor'].total_flow:.2f})",          # 9
        "Séchage doux",                                                 # 10
        f"Buées sécheur ({s['dryer_vapor'].total_flow:.2f})",           # 11
        f"Lactose sec ({s['dry_product'].total_flow:.2f} kg/h)",        # 12
    ]

    node_colors = [
        GOLD, TEAL, "#10B981", NAVY, "#60A5FA",
        RUST if mvr_on else "#818CF8",
        "#F59E0B" if mvr_on else "#64748B",
        GOLD, NAVY, RUST, TEAL, "#64748B", "#34D399",
    ]

    sources = [0, 1, 1, 3, 3, 5, 5, 7, 8, 8, 10, 10]
    targets = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    values = [
        s["whey"].total_flow,
        s["retentate_uf"].total_flow,
        s["permeate_uf"].total_flow,
        s["ro_water"].total_flow,
        s["permeate_ro"].total_flow,
        s["vapor"].total_flow,
        s["concentrate"].total_flow,
        s["concentrate"].total_flow,
        s["mother_liquor"].total_flow,
        s["cake"].total_flow,
        s["dryer_vapor"].total_flow,
        s["dry_product"].total_flow,
    ]
    link_colors = [
        "rgba(226, 183, 106, 0.36)",
        "rgba(45, 212, 191, 0.42)",
        "rgba(56, 189, 248, 0.36)",
        "rgba(96, 165, 250, 0.38)",
        "rgba(56, 189, 248, 0.36)",
        "rgba(251, 146, 60, 0.48)" if mvr_on else "rgba(148, 163, 184, 0.32)",
        "rgba(226, 183, 106, 0.48)",
        "rgba(226, 183, 106, 0.48)",
        "rgba(251, 146, 60, 0.38)",
        "rgba(45, 212, 191, 0.45)",
        "rgba(148, 163, 184, 0.32)",
        "rgba(52, 211, 153, 0.65)",
    ]

    fig = go.Figure(
        data=[
            go.Sankey(
                arrangement="snap",
                node=dict(
                    pad=24,
                    thickness=22,
                    line=dict(color="#08111E", width=1.5),
                    label=labels,
                    color=node_colors,
                    hovertemplate="%{label}<br>Flux : %{value:.2f} kg/h<extra></extra>",
                ),
                link=dict(
                    source=sources,
                    target=targets,
                    value=values,
                    color=link_colors,
                    hovertemplate="%{source.label} → %{target.label}<br>Débit : %{value:.2f} kg/h<extra></extra>",
                ),
            )
        ]
    )
    fig.update_layout(
        title=dict(
            text="<b>Diagramme de Sankey — Flux massiques du procédé (kg/h)</b>",
            font=dict(size=16, color=TXT_MAIN, family="Inter, Segoe UI, sans-serif"),
            x=0.01,
            xanchor="left",
        ),
        height=500,
        margin=dict(l=22, r=22, t=64, b=22),
        paper_bgcolor=CARD_BG,
        font=dict(size=12.5, color=TXT_MAIN, family="Inter, Segoe UI, sans-serif"),
        hoverlabel=dict(bgcolor="#0B1626", bordercolor=GOLD, font=dict(color=TXT_MAIN)),
    )
    return fig


def build_mvr_comparison_chart(evap_results: Dict, mvr_data: Dict) -> go.Figure:
    """Compare la consommation énergétique : Évaporation conventionnelle vs MVR."""
    modes = ["Évaporation conventionnelle<br>(Vapeur vive)", "Évaporation avec MVR<br>(Compression mécanique)"]
    preheat_val = evap_results.get("preheating_kW", evap_results.get("preheating_energy_kW", 0.0))
    evap_val = evap_results.get("evaporation_kW", evap_results.get("vaporization_energy_kW", 0.0))

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Chaleur sensible / appoint thermique (kW)",
            x=modes,
            y=[preheat_val, mvr_data["makeup_thermal_kW"]],
            marker_color=GOLD,
            text=[f"{preheat_val:.1f} kW", f"{mvr_data['makeup_thermal_kW']:.1f} kW"],
            textposition="inside",
            insidetextfont=dict(color="#08111E", size=12),
        )
    )
    fig.add_trace(
        go.Bar(
            name="Vaporisation vapeur vive (kW)",
            x=modes,
            y=[evap_val, 0.0],
            marker_color=NAVY,
            text=[f"{evap_val:.1f} kW", ""],
            textposition="inside",
            insidetextfont=dict(color="#08111E", size=12),
        )
    )
    fig.add_trace(
        go.Bar(
            name="Travail électrique compresseur MVR (kW)",
            x=modes,
            y=[0.0, mvr_data["compressor_power_kW"]],
            marker_color=RUST,
            text=["", f"{mvr_data['compressor_power_kW']:.1f} kW"],
            textposition="inside",
            insidetextfont=dict(color="#08111E", size=12),
        )
    )
    fig.update_layout(barmode="stack")
    return apply_scientific_layout(
        fig,
        title=f"Conventionnel vs MVR (Économie {mvr_data['energy_savings_pct']:.1f}% | COP = {mvr_data['cop_mvr']:.1f})",
        xaxis_title="Configuration de l'évaporateur",
        yaxis_title="Puissance requise (kW)",
        height=385,
    )


def build_unit_composition_donut(stream, title: str) -> go.Figure:
    """Graphique en anneau de la composition massique d'un courant d'équipement."""
    labels = ["Eau", "Lactose", "Protéines", "Minéraux"]
    values = [
        stream.flows["eau"],
        stream.flows["lactose"],
        stream.flows["proteines"],
        stream.flows["mineraux"],
    ]
    colors = [NAVY, GOLD, TEAL, RUST]
    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.58,
                marker=dict(colors=colors, line=dict(color=CARD_BG, width=2.5)),
                textinfo="label+percent",
                textfont=dict(color=TXT_MAIN, size=12),
                hovertemplate="%{label} : %{value:.2f} kg/h (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        title=dict(text=f"<b>{title}</b>", font=dict(size=14.5, color=TXT_MAIN, family="Inter, Segoe UI, sans-serif")),
        height=340,
        margin=dict(l=15, r=15, t=50, b=15),
        paper_bgcolor=CARD_BG,
        font=dict(size=12.5, color=TXT_MAIN),
        showlegend=False,
        hoverlabel=dict(bgcolor="#0B1626", bordercolor=GOLD, font=dict(color=TXT_MAIN)),
    )
    return fig


def build_multistage_profile_chart(simulation: Dict, mode: str = "normalized") -> go.Figure:
    """
    Profil de concentration par paramètre le long des étapes :
    Lactosérum brut -> Perméat UF -> Concentré OI -> Concentré Évap -> Produit sec.
    """
    streams = simulation["streams"]
    stages = [
        ("whey", "Brut", "#94A3B8"),
        ("permeate_uf", "Ultrafiltration", NAVY),
        ("permeate_ro", "Osmose Inverse", TEAL),
        ("concentrate", "Évaporation", RUST),
        ("dry_product", "Lactose sec", GOLD),
    ]
    params_meta = [
        ("eau", "Eau"),
        ("lactose", "Lactose"),
        ("proteines", "Protéines"),
        ("mineraux", "Minéraux"),
        ("dm", "Matière Sèche (%)"),
    ]

    def _val(stream, key: str) -> float:
        if key == "dm":
            tot = sum(stream.flows.values())
            return ((tot - stream.flows["eau"]) / tot * 100.0) if tot > 0 else 0.0
        return float(stream.flows[key])

    peaks = {
        p_key: max(1e-6, max(_val(streams[s_key], p_key) for s_key, _, _ in stages))
        for p_key, _ in params_meta
    }

    fig = go.Figure()
    x_labels = [p_lbl for _, p_lbl in params_meta]

    for s_key, s_lbl, color in stages:
        st_obj = streams[s_key]
        if mode == "normalized":
            y_vals = [(_val(st_obj, p_key) / peaks[p_key]) * 100.0 for p_key, _ in params_meta]
            hover = "%{x} · " + s_lbl + " : %{y:.1f} % du pic<extra></extra>"
        else:
            y_vals = [_val(st_obj, p_key) for p_key, _ in params_meta]
            hover = "%{x} · " + s_lbl + " : %{y:.2f}<extra></extra>"

        fig.add_trace(
            go.Bar(
                name=s_lbl,
                x=x_labels,
                y=y_vals,
                marker_color=color,
                marker_line_width=0,
                hovertemplate=hover,
            )
        )

    fig.update_layout(barmode="group", bargap=0.22, bargroupgap=0.08)
    x_title = (
        "Comparaison multi-étapes (normalisée par rapport au pic)"
        if mode == "normalized"
        else "Paramètres & débits massiques par opération"
    )
    y_title = "% du pic par paramètre" if mode == "normalized" else "Débit (kg/h) / MS (%)"
    fig = apply_scientific_layout(
        fig,
        title="Profil de concentration par paramètre",
        xaxis_title=x_title,
        yaxis_title=y_title,
        height=405,
    )
    if mode == "normalized":
        fig.update_yaxes(range=[0, 110], ticksuffix="%")
    return fig


def build_stage_contribution_chart(simulation: Dict) -> go.Figure:
    """
    Contribution à l'extraction / valorisation globale (%) par opération unitaire.
    """
    streams = simulation["streams"]
    whey = streams["whey"]

    eau_in = max(1e-6, float(whey.flows["eau"]))
    prot_in = max(1e-6, float(whey.flows["proteines"]))
    lac_in = max(1e-6, float(whey.flows["lactose"]))
    min_in = max(1e-6, float(whey.flows["mineraux"]))

    uf_eau = float(streams["retentate_uf"].flows["eau"]) / eau_in * 100.0
    oi_eau = float(streams["ro_water"].flows["eau"]) / eau_in * 100.0
    evap_eau = float(streams["vapor"].flows["eau"]) / eau_in * 100.0
    sep_eau = max(0.0, (float(streams["mother_liquor"].flows["eau"]) + float(streams["dryer_vapor"].flows["eau"])) / eau_in * 100.0)

    uf_prot = float(streams["retentate_uf"].flows["proteines"]) / prot_in * 100.0
    ml_prot = float(streams["mother_liquor"].flows["proteines"]) / prot_in * 100.0

    dry_lac = float(streams["dry_product"].flows["lactose"]) / lac_in * 100.0
    ml_lac = float(streams["mother_liquor"].flows["lactose"]) / lac_in * 100.0

    uf_min = float(streams["retentate_uf"].flows["mineraux"]) / min_in * 100.0
    ml_min = float(streams["mother_liquor"].flows["mineraux"]) / min_in * 100.0

    categories = ["Minéraux séparés", "Lactose cristallisé", "Protéines (WPC)", "Eau extraite"]
    stage_series = [
        ("Ultrafiltration", [uf_min, 0.0, uf_prot, uf_eau], TEAL),
        ("Osmose Inverse", [0.0, 0.0, 0.0, oi_eau], NAVY),
        ("Évaporation", [0.0, 0.0, 0.0, evap_eau], RUST),
        ("Cristallisation & S/L", [ml_min, dry_lac, ml_prot, sep_eau], GOLD),
    ]
    totals = [
        min(100.0, uf_min + ml_min),
        min(100.0, dry_lac),
        min(100.0, uf_prot),
        min(100.0, oi_eau + evap_eau + sep_eau),
    ]

    fig = go.Figure()
    for name, vals, color in stage_series:
        fig.add_trace(
            go.Bar(
                name=name,
                y=categories,
                x=vals,
                orientation="h",
                marker_color=color,
                hovertemplate="%{y} · " + name + " : %{x:.1f} %<extra></extra>",
            )
        )

    for cat, tot in zip(categories, totals):
        fig.add_annotation(
            x=min(102.0, tot + 2.5),
            y=cat,
            text=f"<b>{tot:.1f} %</b>",
            showarrow=False,
            font=dict(size=12, color=TXT_MAIN),
            xanchor="left",
        )

    fig.update_layout(barmode="stack")
    fig = apply_scientific_layout(
        fig,
        title="Contribution à la valorisation globale (%)",
        xaxis_title="Part traitée / valorisée par opération (%)",
        yaxis_title="",
        height=405,
    )
    fig.update_xaxes(range=[0, 118], ticksuffix="%")
    fig.update_layout(margin=dict(l=135))
    return fig
