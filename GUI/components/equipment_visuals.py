"""
Visualisations industrielles vectorielles et interactives (SVG + HTML/JS) :
1. Schéma PFD interactif complet « LactoFlow Studio » en disposition 2 rangées
   alignées (zéro chevauchement), survol de flux, inspection au clic, zoom/pan
   et exportation SVG directe.
2. Schémas en coupe P&ID animés et détaillés pour chaque opération unitaire.
"""

import json
from typing import Dict
import streamlit.components.v1 as components


def _unit_payload(simulation: Dict, mvr_data: Dict) -> Dict:
    """Prépare un dictionnaire JSON sérialisable de tous les courants et métriques."""
    s = simulation["streams"]
    r = simulation["results"]
    p = simulation["parameters"]

    def _s_info(key: str, label: str, temp_c: float = None, press_kpa: float = None) -> Dict:
        st_obj = s[key]
        return {
            "key": key,
            "label": label,
            "total": round(st_obj.total_flow, 2),
            "eau": round(st_obj.flows["eau"], 2),
            "lactose": round(st_obj.flows["lactose"], 2),
            "proteines": round(st_obj.flows["proteines"], 2),
            "mineraux": round(st_obj.flows["mineraux"], 2),
            "dm_pct": round(st_obj.dry_matter_fraction * 100.0, 2),
            "temp_c": round(temp_c, 1) if temp_c is not None else None,
            "press_kpa": round(press_kpa, 1) if press_kpa is not None else None,
        }

    t_cryst_final = float(p["crystallization_temperatures"][-1])
    t_evap = float(p["evap_temperature"])
    p_evap = float(p["evap_pressure"])
    t_feed = float(p["feed_temperature"])
    p_feed = float(p["feed_pressure"])

    streams_map = {
        "S01": _s_info("whey", "S01 · Lactosérum brut", t_feed, p_feed),
        "S02": _s_info("retentate_uf", "S02 · Rétentat UF (WPC)", t_feed, p_feed),
        "S03": _s_info("permeate_uf", "S03 · Perméat UF", t_feed, p_feed),
        "S04": _s_info("ro_water", "S04 · Perméat eau pure OI", t_feed, 101.3),
        "S05": _s_info("permeate_ro", "S05 · Concentré OI", t_feed, p_feed),
        "S06": _s_info("vapor", "S06 · Vapeur d'évaporation", r["water_saturation_temp_C"], p_evap),
        "S07": _s_info("concentrate", "S07 · Concentré évaporateur", t_evap, p_evap),
        "S08": _s_info("concentrate", "S08 · Suspension cristallisée", t_cryst_final, 101.3),
        "S09": _s_info("mother_liquor", "S09 · Liqueur mère", t_cryst_final, 101.3),
        "S10": _s_info("cake", "S10 · Gâteau cristaux humide", t_cryst_final, 101.3),
        "S11": _s_info("dryer_vapor", "S11 · Buées sécheur", 65.0, 101.3),
        "S12": _s_info("dry_product", "S12 · α-Lactose monohydraté sec", 40.0, 101.3),
    }

    units_map = {
        "WHEY": {
            "code": "WHEY",
            "title": "01 · Réception Lactosérum",
            "role": "Cuve tampon de réception & homogénéisation thermique du lactosérum fromager.",
            "inlet": "Alimentation brute",
            "outlet": f"S01 : {streams_map['S01']['total']:.1f} kg/h ({streams_map['S01']['dm_pct']:.1f}% MS)",
            "kpi": f"T = {t_feed:.1f} °C · P = {p_feed:.1f} kPa",
            "note": f"Charge lactose entrant : {streams_map['S01']['lactose']:.2f} kg/h.",
        },
        "UF": {
            "code": "UF",
            "title": "02 · Ultrafiltration Tangentielle",
            "role": "Séparation membranaire sélective des protéines sériques (WPC) avant concentration.",
            "inlet": f"S01 : {streams_map['S01']['total']:.1f} kg/h",
            "outlet": f"S03 : {streams_map['S03']['total']:.1f} kg/h | S02 : {streams_map['S02']['total']:.2f} kg/h",
            "kpi": f"Rétention protéines : {p['uf_protein_retention']*100:.1f} %",
            "note": "L'élimination des protéines évite le moussage à l'évaporation et augmente la pureté cristalline.",
        },
        "OI": {
            "code": "OI",
            "title": "03 · Osmose Inverse Haute Pression",
            "role": "Pré-concentration athermique sur membrane dense (extraction d'eau sans changement de phase).",
            "inlet": f"S03 : {streams_map['S03']['total']:.1f} kg/h",
            "outlet": f"S05 : {streams_map['S05']['total']:.1f} kg/h | Eau S04 : {streams_map['S04']['total']:.1f} kg/h",
            "kpi": f"{'Active' if p['ro_enabled'] else 'Bypass'} · {r['ro_dry_matter_percent']:.1f} % MS",
            "note": f"Eau retirée à froid : {r['ro_water_removed_kg_h']:.1f} kg/h ({r['ro_water_removal_percent']:.1f} %).",
        },
        "EVAP": {
            "code": "EVAP",
            "title": "04 · Évaporation Sous Vide" + (" + MVR" if mvr_data.get("mvr_enabled") else ""),
            "role": "Concentration sous vide jusqu'au seuil de sursaturation avec recompression de vapeur MVR.",
            "inlet": f"S05 : {streams_map['S05']['total']:.1f} kg/h",
            "outlet": f"S07 : {streams_map['S07']['total']:.1f} kg/h | Vapeur S06 : {streams_map['S06']['total']:.1f} kg/h",
            "kpi": (
                f"P = {p_evap:.0f} kPa · T = {t_evap:.1f} °C · {r['evaporation_energy_kW']:.1f} kW"
                + (f" (MVR COP {mvr_data['cop_mvr']:.1f})" if mvr_data.get("mvr_enabled") else "")
            ),
            "note": f"T_sat = {r['water_saturation_temp_C']:.2f} °C · EPE lactose = +{r['boiling_point_elevation_lactose_C']:.2f} °C.",
        },
        "CRIST": {
            "code": "CRIST",
            "title": "05 · Cristallisation Contrôlée",
            "role": "Refroidissement étagé pilotant la nucléation et la croissance de l'α-lactose monohydraté.",
            "inlet": f"S07 : {streams_map['S07']['total']:.1f} kg/h ({r['concentrate_dry_matter_percent']:.1f} % MS)",
            "outlet": f"S08 : {streams_map['S08']['total']:.1f} kg/h (cristaux + liqueur)",
            "kpi": f"Paliers {' → '.join(f'{t:.0f}' for t in p['crystallization_temperatures'])} °C · Rend. {r['crystallization_yield_percent']:.1f} %",
            "note": f"Cristaux α-monohydratés formés : {r['crystallized_monohydrate_kg_h']:.2f} kg/h (McLeod 2007).",
        },
        "SEP": {
            "code": "SEP",
            "title": "06 · Séparation Solide / Liquide",
            "role": "Centrifugation décanteuse séparant les cristaux d'α-lactose de la liqueur mère minérale.",
            "inlet": f"S08 : {streams_map['S08']['total']:.1f} kg/h",
            "outlet": f"Gâteau S10 : {streams_map['S10']['total']:.2f} kg/h | LM S09 : {streams_map['S09']['total']:.2f} kg/h",
            "kpi": f"Rétention liqueur mère : {p['cake_water_retention']*100:.1f} %",
            "note": f"Récupération lactose gâteau : {r['cake_lactose_recovery_percent']:.2f} %.",
        },
        "DRY": {
            "code": "DRY",
            "title": "07 · Séchage Doux à Lit Fluidisé",
            "role": "Élimination de l'eau libre de surface tout en préservant l'eau structurale du monohydrate.",
            "inlet": f"Gâteau S10 : {streams_map['S10']['total']:.2f} kg/h",
            "outlet": f"Produit S12 : {streams_map['S12']['total']:.2f} kg/h | Buées S11 : {streams_map['S11']['total']:.2f} kg/h",
            "kpi": f"Pureté cristaux : {r['crystal_purity_dry_percent']:.1f} % · {'Actif' if p['include_drying'] else 'Inactif'}",
            "note": f"Eau de cristallisation conservée : {r['water_of_crystallization_kg_h']:.2f} kg/h.",
        },
        "PROD": {
            "code": "PROD",
            "title": "Produit Final · α-Lactose Monohydraté",
            "role": "Lactose cristallisé haute pureté valorisé prêt pour tamisage et conditionnement.",
            "inlet": f"S12 : {streams_map['S12']['total']:.2f} kg/h",
            "outlet": f"Stockage silo ({streams_map['S12']['dm_pct']:.1f} % MS)",
            "kpi": f"{streams_map['S12']['total']:.2f} kg/h · Pureté {r['crystal_purity_dry_percent']:.1f} %",
            "note": f"Lactose anhydre équiv. : {streams_map['S12']['lactose']:.2f} kg/h.",
        },
    }
    return {"streams": streams_map, "units": units_map}


def _fmt_compact_flow(val: float) -> str:
    if val >= 1000.0:
        return f"{val:,.0f} kg/h".replace(",", " ")
    if val >= 100.0:
        return f"{val:.1f} kg/h"
    return f"{val:.2f} kg/h"


def render_interactive_pfd_svg(
    simulation: Dict,
    mvr_data: Dict,
    highlight_unit: str = "",
    height: int = 0,
) -> None:
    """
    Affiche la visualisation complète du procédé en 2 rangées strictement alignées,
    avec zéro chevauchement de texte/tuyauterie, info-bulles au survol,
    inspecteur détaillé au clic, zoom/pan et export SVG.
    """
    s = simulation["streams"]
    r = simulation["results"]
    p = simulation["parameters"]
    mvr_on = bool(mvr_data.get("mvr_enabled", False))
    payload_json = json.dumps(_unit_payload(simulation, mvr_data))

    # Palette Blueprint SCADA Sombre Haute Lisibilité
    BG_CANVAS = "#0A1524"
    CARD_BG = "#112236"
    CARD_HL = "#1A2E47"
    BORDER = "#294666"
    TXT_MAIN = "#F1F5F9"
    TXT_MUTED = "#94A3B8"
    GOLD = "#E2B76A"
    CYAN = "#38BDF8"
    TEAL = "#2DD4BF"
    AMBER = "#FB923C"
    EMERALD = "#34D399"

    # Géométrie strictement orthogonale (4 colonnes alignées sur 2 rangées)
    # viewBox = 0 0 1320 684
    col_x = [165, 485, 805, 1125]
    y1, y2 = 200, 500
    bw, bh = 216, 136  # hw=108, hh=68

    def _unit_card(
        code: str,
        step_num: str,
        cx: float,
        cy: float,
        title: str,
        role: str,
        kpi1: str,
        kpi2: str,
        status_txt: str,
        accent: str,
        icon_svg: str,
    ) -> str:
        is_hl = code == highlight_unit
        border = GOLD if is_hl else (AMBER if (code == "EVAP" and mvr_on) else accent)
        bg = CARD_HL if is_hl else CARD_BG
        hdr_bg = "#3E2B14" if is_hl else ("#3A2312" if (code == "EVAP" and mvr_on) else "#162C46")
        sw = "2.6" if is_hl else "1.6"
        x0, y0 = cx - bw / 2, cy - bh / 2
        tx = x0 + 74  # colonne texte strictement à droite de l'icône (icône finit à x0+64)
        glow_cls = "unit-node is-active" if is_hl else "unit-node"

        return f"""
        <g class="{glow_cls}" data-unit="{code}" style="cursor:pointer;">
            <rect x="{x0}" y="{y0}" width="{bw}" height="{bh}" rx="12" fill="{bg}" stroke="{border}" stroke-width="{sw}" filter="url(#cardShadow)"/>
            <path d="M {x0+12} {y0} L {x0+bw-12} {y0} Q {x0+bw} {y0} {x0+bw} {y0+12} L {x0+bw} {y0+32} L {x0} {y0+32} L {x0} {y0+12} Q {x0} {y0} {x0+12} {y0} Z" fill="{hdr_bg}"/>
            <line x1="{x0}" y1="{y0+32}" x2="{x0+bw}" y2="{y0+32}" stroke="{border}" stroke-opacity="0.55" stroke-width="1"/>
            <rect x="{x0+10}" y="{y0+7}" width="24" height="18" rx="5" fill="{border}" fill-opacity="0.22" stroke="{border}" stroke-width="0.9"/>
            <text x="{x0+22}" y="{y0+19.5}" text-anchor="middle" font-size="10.5" font-weight="800" fill="{border}" font-family="JetBrains Mono, monospace">{step_num}</text>
            <text x="{x0+42}" y="{y0+20}" text-anchor="start" font-size="11.5" font-weight="800" fill="{TXT_MAIN}" letter-spacing="0.4">{title}</text>
            {icon_svg}
            <text x="{tx}" y="{y0+52}" text-anchor="start" font-size="11" font-weight="600" fill="{TXT_MUTED}">{role}</text>
            <text x="{tx}" y="{y0+76}" text-anchor="start" font-size="13.5" font-weight="800" fill="{TXT_MAIN}" font-family="JetBrains Mono, monospace">{kpi1}</text>
            <text x="{tx}" y="{y0+98}" text-anchor="start" font-size="11.5" font-weight="700" fill="{accent}">{kpi2}</text>
            <rect x="{tx}" y="{y0+108}" width="128" height="18" rx="9" fill="{border}" fill-opacity="0.14"/>
            <text x="{tx+8}" y="{y0+120.5}" text-anchor="start" font-size="9.5" font-weight="700" fill="{border}">{status_txt}</text>
        </g>
        """

    # Icônes techniques confinées strictement dans [x0+10 .. x0+64] × [y0+40 .. y0+126]
    def _icon_whey(cx: float, cy: float) -> str:
        ix = cx - 108 + 14  # x0+14 .. x0+58 (w=44)
        iy = cy - 68 + 46   # y0+46 .. y0+120 (h=74)
        return f"""
        <rect x="{ix+4}" y="{iy+8}" width="36" height="58" rx="8" fill="#18324F" stroke="{GOLD}" stroke-width="1.6"/>
        <rect x="{ix+7}" y="{iy+24}" width="30" height="39" rx="5" fill="url(#wheyLiq)"/>
        <rect x="{ix+15}" y="{iy}" width="14" height="8" rx="2" fill="{CYAN}"/>
        <line x1="{ix+22}" y1="{iy+8}" x2="{ix+22}" y2="{iy+54}" stroke="{TXT_MAIN}" stroke-width="1.8"/>
        <line x1="{ix+12}" y1="{iy+48}" x2="{ix+32}" y2="{iy+48}" stroke="{TXT_MAIN}" stroke-width="2.4" stroke-linecap="round"/>
        """

    def _icon_uf(cx: float, cy: float) -> str:
        ix = cx - 108 + 12
        iy = cy - 68 + 52
        return f"""
        <rect x="{ix+2}" y="{iy+6}" width="44" height="48" rx="8" fill="#133340" stroke="{TEAL}" stroke-width="1.6"/>
        <line x1="{ix+6}" y1="{iy+22}" x2="{ix+42}" y2="{iy+22}" stroke="{TEAL}" stroke-width="2" stroke-dasharray="4 3"/>
        <line x1="{ix+6}" y1="{iy+36}" x2="{ix+42}" y2="{iy+36}" stroke="{TEAL}" stroke-width="2" stroke-dasharray="4 3"/>
        <circle cx="{ix+16}" cy="{iy+14}" r="2.2" fill="{GOLD}"/>
        <circle cx="{ix+30}" cy="{iy+14}" r="2.2" fill="{GOLD}"/>
        <circle cx="{ix+24}" cy="{iy+45}" r="2" fill="{CYAN}"/>
        """

    def _icon_oi(cx: float, cy: float) -> str:
        ix = cx - 108 + 12
        iy = cy - 68 + 52
        return f"""
        <rect x="{ix+2}" y="{iy+6}" width="44" height="46" rx="18" fill="#102C48" stroke="{CYAN}" stroke-width="1.6"/>
        <line x1="{ix+10}" y1="{iy+29}" x2="{ix+38}" y2="{iy+29}" stroke="{CYAN}" stroke-width="2.2"/>
        <path d="M {ix+14} {iy+18} L {ix+34} {iy+18}" stroke="{TXT_MAIN}" stroke-width="1.4" stroke-dasharray="3 2"/>
        <path d="M {ix+14} {iy+40} L {ix+34} {iy+40}" stroke="{CYAN}" stroke-width="1.4" stroke-dasharray="3 2"/>
        """

    def _icon_evap(cx: float, cy: float) -> str:
        ix = cx - 108 + 12
        iy = cy - 68 + 44
        col = AMBER if mvr_on else GOLD
        return f"""
        <rect x="{ix+2}" y="{iy+8}" width="20" height="60" rx="5" fill="#2A2018" stroke="{col}" stroke-width="1.6"/>
        <line x1="{ix+8}" y1="{iy+14}" x2="{ix+8}" y2="{iy+62}" stroke="{col}" stroke-width="1.5"/>
        <line x1="{ix+16}" y1="{iy+14}" x2="{ix+16}" y2="{iy+62}" stroke="{col}" stroke-width="1.5"/>
        <rect x="{ix+28}" y="{iy+4}" width="18" height="58" rx="8" fill="#162F4A" stroke="{CYAN}" stroke-width="1.5"/>
        <line x1="{ix+22}" y1="{iy+52}" x2="{ix+28}" y2="{iy+52}" stroke="{TXT_MAIN}" stroke-width="2"/>
        """

    def _icon_crist(cx: float, cy: float) -> str:
        ix = cx - 108 + 12
        iy = cy - 68 + 46
        return f"""
        <path d="M {ix+6} {iy+6} L {ix+42} {iy+6} L {ix+42} {iy+48} L {ix+24} {iy+66} L {ix+6} {iy+48} Z" fill="#142C44" stroke="{GOLD}" stroke-width="1.6"/>
        <line x1="{ix+24}" y1="{iy}" x2="{ix+24}" y2="{iy+46}" stroke="{TXT_MAIN}" stroke-width="1.6"/>
        <line x1="{ix+13}" y1="{iy+36}" x2="{ix+35}" y2="{iy+36}" stroke="{TXT_MAIN}" stroke-width="2"/>
        <polygon points="{ix+18},{iy+48} {ix+22},{iy+52} {ix+18},{iy+56} {ix+14},{iy+52}" fill="{GOLD}"/>
        <polygon points="{ix+30},{iy+46} {ix+35},{iy+51} {ix+30},{iy+56} {ix+25},{iy+51}" fill="{GOLD}"/>
        """

    def _icon_sep(cx: float, cy: float) -> str:
        ix = cx - 108 + 12
        iy = cy - 68 + 50
        return f"""
        <circle cx="{ix+24}" cy="{iy+32}" r="22" fill="#142940" stroke="{CYAN}" stroke-width="1.7"/>
        <circle cx="{ix+24}" cy="{iy+32}" r="13" fill="none" stroke="{GOLD}" stroke-width="2.2" stroke-dasharray="6 3"/>
        <circle cx="{ix+24}" cy="{iy+32}" r="5" fill="{TXT_MAIN}"/>
        """

    def _icon_dry(cx: float, cy: float) -> str:
        ix = cx - 108 + 12
        iy = cy - 68 + 48
        return f"""
        <rect x="{ix+4}" y="{iy+8}" width="40" height="52" rx="8" fill="#281F18" stroke="{AMBER}" stroke-width="1.6"/>
        <line x1="{ix+8}" y1="{iy+44}" x2="{ix+40}" y2="{iy+44}" stroke="{TXT_MAIN}" stroke-width="2" stroke-dasharray="4 3"/>
        <path d="M {ix+12} {iy+34} Q {ix+24} {iy+22} {ix+36} {iy+34}" fill="none" stroke="{GOLD}" stroke-width="2"/>
        <circle cx="{ix+18}" cy="{iy+24}" r="1.8" fill="{GOLD}"/>
        <circle cx="{ix+28}" cy="{iy+20}" r="1.8" fill="{GOLD}"/>
        """

    t_cryst_str = "→".join(f"{t:.0f}" for t in p["crystallization_temperatures"]) + " °C"

    cards = [
        _unit_card(
            "WHEY", "01", col_x[0], y1, "LACTOSÉRUM BRUT", "Réception & stockage",
            _fmt_compact_flow(s["whey"].total_flow),
            f"{s['whey'].dry_matter_fraction*100:.1f}% MS · {p['feed_temperature']:.0f} °C",
            f"● Lac. {s['whey'].flows['lactose']:.1f} kg/h", GOLD, _icon_whey(col_x[0], y1),
        ),
        _unit_card(
            "UF", "02", col_x[1], y1, "ULTRAFILTRATION", "Extraction protéines",
            f"Rét. {p['uf_protein_retention']*100:.1f} %",
            f"Perm. {_fmt_compact_flow(s['permeate_uf'].total_flow)}",
            f"● WPC {s['retentate_uf'].total_flow:.2f} kg/h", TEAL, _icon_uf(col_x[1], y1),
        ),
        _unit_card(
            "OI", "03", col_x[2], y1, "OSMOSE INVERSE", "Pré-concentration",
            f"{r['ro_dry_matter_percent']:.1f} % MS",
            f"Eau -{_fmt_compact_flow(s['ro_water'].total_flow)}",
            "● MEMBRANE ACTIVE" if p["ro_enabled"] else "○ MODE BYPASS", CYAN, _icon_oi(col_x[2], y1),
        ),
        _unit_card(
            "EVAP", "04", col_x[3], y1, "ÉVAPORATION VIDE", "Concentration thermique",
            f"{r['concentrate_dry_matter_percent']:.1f} % MS",
            f"{p['evap_temperature']:.1f}°C · {p['evap_pressure']:.0f} kPa",
            f"⚡ MVR COP {mvr_data['cop_mvr']:.1f}" if mvr_on else f"● {r['evaporation_energy_kW']:.1f} kW th.",
            AMBER if mvr_on else GOLD, _icon_evap(col_x[3], y1),
        ),
        _unit_card(
            "CRIST", "05", col_x[0], y2, "CRISTALLISATION", "α-Lactose monohydraté",
            f"Rend. {r['crystallization_yield_percent']:.1f} %",
            t_cryst_str,
            f"● {r['crystallized_monohydrate_kg_h']:.1f} kg/h crist.", GOLD, _icon_crist(col_x[0], y2),
        ),
        _unit_card(
            "SEP", "06", col_x[1], y2, "SÉPARATION S/L", "Centrifugation",
            _fmt_compact_flow(s["cake"].total_flow),
            f"Rét. LM {p['cake_water_retention']*100:.1f} %",
            f"● Récup. {r['cake_lactose_recovery_percent']:.1f} %", CYAN, _icon_sep(col_x[1], y2),
        ),
        _unit_card(
            "DRY", "07", col_x[2], y2, "SÉCHAGE DOUX", "Lit fluidisé convectif",
            _fmt_compact_flow(s["dry_product"].total_flow),
            f"Buées {s['dryer_vapor'].total_flow:.2f} kg/h",
            "● SÉCHAGE ACTIF" if p["include_drying"] else "○ SÉCHAGE INACTIF", EMERALD, _icon_dry(col_x[2], y2),
        ),
    ]

    # Carte Produit Final (col_x[3], y2)
    px, py = col_x[3], y2
    px0, py0 = px - bw / 2, py - bh / 2
    final_hl = highlight_unit == "PROD"
    final_card = f"""
    <g class="unit-node {'is-active' if final_hl else ''}" data-unit="PROD" style="cursor:pointer;">
        <rect x="{px0}" y="{py0}" width="{bw}" height="{bh}" rx="14" fill="url(#finalGrad)" stroke="{GOLD}" stroke-width="{'2.8' if final_hl else '2.0'}" filter="url(#cardShadow)"/>
        <rect x="{px0+14}" y="{py0+12}" width="188" height="20" rx="10" fill="rgba(16, 185, 129, 0.2)" stroke="{EMERALD}" stroke-width="0.9"/>
        <text x="{px}" y="{py0+25.5}" text-anchor="middle" font-size="10" font-weight="800" fill="{EMERALD}" letter-spacing="0.8">PRODUIT FINAL VALORISÉ</text>
        <text x="{px}" y="{py0+52}" text-anchor="middle" font-size="13.5" font-weight="800" fill="{TXT_MAIN}">α-Lactose Monohydraté</text>
        <text x="{px}" y="{py0+84}" text-anchor="middle" font-size="22" font-weight="900" fill="{GOLD}" font-family="JetBrains Mono, monospace">{s['dry_product'].total_flow:.2f} kg/h</text>
        <text x="{px}" y="{py0+112}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#D1FAE5">Pureté sèche : {r['crystal_purity_dry_percent']:.1f} %</text>
    </g>
    """

    # Tuyauterie horizontale Rangée 1 & 2 + pastilles S01..S12 dans les espaces de 104px
    pipes = []
    r1_pipes = [
        ("S01", col_x[0] + bw / 2, col_x[1] - bw / 2, s["whey"].total_flow, GOLD, "arrGold"),
        ("S03", col_x[1] + bw / 2, col_x[2] - bw / 2, s["permeate_uf"].total_flow, CYAN, "arrCyan"),
        ("S05", col_x[2] + bw / 2, col_x[3] - bw / 2, s["permeate_ro"].total_flow, CYAN, "arrCyan"),
    ]
    for code, x0, x1, val, col, mk in r1_pipes:
        mx = 0.5 * (x0 + x1)
        pipes.append(f"""
        <g class="stream-link" data-stream="{code}" style="cursor:pointer;">
            <line x1="{x0}" y1="{y1}" x2="{x1-5}" y2="{y1}" stroke="{col}" stroke-opacity="0.25" stroke-width="8"/>
            <line x1="{x0}" y1="{y1}" x2="{x1-5}" y2="{y1}" stroke="{col}" stroke-width="2.8" class="flow-anim" marker-end="url(#{mk})"/>
            <rect x="{mx-44}" y="{y1-38}" width="88" height="28" rx="7" fill="#0E1D30" stroke="{col}" stroke-opacity="0.7" stroke-width="1.2"/>
            <text x="{mx}" y="{y1-26.5}" text-anchor="middle" font-size="9" font-weight="800" fill="{col}" font-family="JetBrains Mono, monospace">{code}</text>
            <text x="{mx}" y="{y1-14.5}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{TXT_MAIN}" font-family="JetBrains Mono, monospace">{_fmt_compact_flow(val)}</text>
        </g>
        """)

    # Corridor inter-rangées STRICTEMENT DÉGAGÉ à y = 398 (entre aux bas y=364 et rangée 2 haut y=432)
    ev_x, cr_x = col_x[3], col_x[0]
    y_corr = 398
    pipes.append(f"""
    <g class="stream-link" data-stream="S07" style="cursor:pointer;">
        <path d="M {ev_x} {y1 + bh/2} L {ev_x} {y_corr} L {cr_x} {y_corr} L {cr_x} {y2 - bh/2 - 5}"
              fill="none" stroke="{GOLD}" stroke-opacity="0.20" stroke-width="8"/>
        <path d="M {ev_x} {y1 + bh/2} L {ev_x} {y_corr} L {cr_x} {y_corr} L {cr_x} {y2 - bh/2 - 5}"
              fill="none" stroke="{GOLD}" stroke-width="3" class="flow-anim" marker-end="url(#arrGold)"/>
        <rect x="520" y="{y_corr-16}" width="250" height="32" rx="16" fill="#18273B" stroke="{GOLD}" stroke-width="1.4"/>
        <text x="645" y="{y_corr+4}" text-anchor="middle" font-size="11.5" font-weight="800" fill="{GOLD}" font-family="JetBrains Mono, monospace">S07 · Concentré : {s['concentrate'].total_flow:.1f} kg/h ({r['concentrate_dry_matter_percent']:.1f}% MS)</text>
    </g>
    """)

    r2_pipes = [
        ("S08", col_x[0] + bw / 2, col_x[1] - bw / 2, s["concentrate"].total_flow, GOLD, "arrGold"),
        ("S10", col_x[1] + bw / 2, col_x[2] - bw / 2, s["cake"].total_flow, TEAL, "arrTeal"),
        ("S12", col_x[2] + bw / 2, col_x[3] - bw / 2, s["dry_product"].total_flow, EMERALD, "arrEmerald"),
    ]
    for code, x0, x1, val, col, mk in r2_pipes:
        mx = 0.5 * (x0 + x1)
        pipes.append(f"""
        <g class="stream-link" data-stream="{code}" style="cursor:pointer;">
            <line x1="{x0}" y1="{y2}" x2="{x1-5}" y2="{y2}" stroke="{col}" stroke-opacity="0.25" stroke-width="8"/>
            <line x1="{x0}" y1="{y2}" x2="{x1-5}" y2="{y2}" stroke="{col}" stroke-width="2.8" class="flow-anim" marker-end="url(#{mk})"/>
            <rect x="{mx-44}" y="{y2-38}" width="88" height="28" rx="7" fill="#0E1D30" stroke="{col}" stroke-opacity="0.7" stroke-width="1.2"/>
            <text x="{mx}" y="{y2-26.5}" text-anchor="middle" font-size="9" font-weight="800" fill="{col}" font-family="JetBrains Mono, monospace">{code}</text>
            <text x="{mx}" y="{y2-14.5}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{TXT_MAIN}" font-family="JetBrains Mono, monospace">{_fmt_compact_flow(val)}</text>
        </g>
        """)

    # Co-produits & flux auxiliaires (y=306..364 sous R1, y=606..664 sous R2)
    aux_items = [
        ("S02", col_x[1], y1 + bh / 2, 306, "S02 · RÉTENTAT WPC", f"{s['retentate_uf'].total_flow:.2f} kg/h · Prot.", TEAL, "arrTeal"),
        ("S04", col_x[2], y1 + bh / 2, 306, "S04 · EAU PURE OI", f"{s['ro_water'].total_flow:.1f} kg/h · Eau", CYAN, "arrCyan"),
        ("S09", col_x[1], y2 + bh / 2, 606, "S09 · LIQUEUR MÈRE", f"{s['mother_liquor'].total_flow:.2f} kg/h · Dissous", AMBER, "arrAmber"),
        ("S11", col_x[2], y2 + bh / 2, 606, "S11 · BUÉES SÉCHEUR", f"{s['dryer_vapor'].total_flow:.2f} kg/h · Eau", TXT_MUTED, "arrSlate"),
    ]
    for code, ax, y_start, box_top, t_lbl, v_lbl, col, mk in aux_items:
        pipes.append(f"""
        <g class="stream-link" data-stream="{code}" style="cursor:pointer;">
            <line x1="{ax}" y1="{y_start}" x2="{ax}" y2="{box_top-5}" stroke="{col}" stroke-width="2.2" class="flow-anim" marker-end="url(#{mk})"/>
            <rect x="{ax-92}" y="{box_top}" width="184" height="54" rx="10" fill="#0F1F33" stroke="{col}" stroke-opacity="0.78" stroke-width="1.4"/>
            <text x="{ax}" y="{box_top+21}" text-anchor="middle" font-size="10.5" font-weight="800" fill="{col}" letter-spacing="0.4">{t_lbl}</text>
            <text x="{ax}" y="{box_top+41}" text-anchor="middle" font-size="11.5" font-weight="700" fill="{TXT_MAIN}" font-family="JetBrains Mono, monospace">{v_lbl}</text>
        </g>
        """)

    # Boucle MVR ou Condenseur dans le corridor supérieur [y=16..108] au-dessus de EVAP (x=1125)
    if mvr_on:
        mvr_block = f"""
        <g class="stream-link" data-stream="S06" style="cursor:pointer;">
            <path d="M {ev_x - 62} {y1 - bh/2} L {ev_x - 62} 102 L 964 102 L 964 49 L 995 49"
                  fill="none" stroke="{AMBER}" stroke-width="2.8" class="mvr-anim" marker-end="url(#arrAmber)"/>
            <path d="M 1250 49 L 1286 49 L 1286 102 L {ev_x + 62} 102 L {ev_x + 62} {y1 - bh/2 - 5}"
                  fill="none" stroke="{AMBER}" stroke-width="2.8" class="mvr-anim" marker-end="url(#arrAmber)"/>
            <rect x="1000" y="16" width="250" height="66" rx="12" fill="#2A1D12" stroke="{AMBER}" stroke-width="2.0" filter="url(#cardShadow)"/>
            <text x="1125" y="36" text-anchor="middle" font-size="11" font-weight="800" fill="{AMBER}" letter-spacing="0.5">⚡ COMPRESSEUR MVR ACTIF</text>
            <text x="1125" y="55" text-anchor="middle" font-size="12" font-weight="800" fill="{TXT_MAIN}" font-family="JetBrains Mono, monospace">W = {mvr_data['compressor_power_kW']:.1f} kW · COP = {mvr_data['cop_mvr']:.1f}</text>
            <text x="1125" y="72" text-anchor="middle" font-size="10.5" font-weight="700" fill="{EMERALD}">Économie énergie : -{mvr_data['energy_savings_pct']:.0f} % ({s['vapor'].total_flow:.1f} kg/h)</text>
        </g>
        """
    else:
        mvr_block = f"""
        <g class="stream-link" data-stream="S06" style="cursor:pointer;">
            <line x1="{ev_x}" y1="{y1 - bh/2}" x2="{ev_x}" y2="82" stroke="{GOLD}" stroke-width="2.5" class="flow-anim" marker-end="url(#arrGold)"/>
            <rect x="1005" y="18" width="240" height="58" rx="11" fill="#13263C" stroke="{BORDER}" stroke-width="1.5" stroke-dasharray="5 3"/>
            <text x="1125" y="40" text-anchor="middle" font-size="11" font-weight="800" fill="{GOLD}">S06 · VAPEUR → CONDENSEUR</text>
            <text x="1125" y="60" text-anchor="middle" font-size="11.5" font-weight="700" fill="{TXT_MAIN}" font-family="JetBrains Mono, monospace">{s['vapor'].total_flow:.1f} kg/h (MVR en veille)</text>
        </g>
        """

    svg_inner = f"""
    <defs>
        <pattern id="bpGrid" width="28" height="28" patternUnits="userSpaceOnUse">
            <circle cx="14" cy="14" r="0.9" fill="#334E6F" fill-opacity="0.45"/>
        </pattern>
        <linearGradient id="wheyLiq" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#FDE68A" stop-opacity="0.88"/>
            <stop offset="100%" stop-color="#D97706" stop-opacity="0.72"/>
        </linearGradient>
        <linearGradient id="finalGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#113832"/>
            <stop offset="100%" stop-color="#0B2239"/>
        </linearGradient>
        <filter id="cardShadow" x="-8%" y="-8%" width="116%" height="120%">
            <feDropShadow dx="0" dy="6" stdDeviation="6" flood-color="#020812" flood-opacity="0.55"/>
        </filter>
        <marker id="arrGold" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{GOLD}"/></marker>
        <marker id="arrCyan" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{CYAN}"/></marker>
        <marker id="arrTeal" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{TEAL}"/></marker>
        <marker id="arrEmerald" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{EMERALD}"/></marker>
        <marker id="arrAmber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{AMBER}"/></marker>
        <marker id="arrSlate" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{TXT_MUTED}"/></marker>
    </defs>
    <rect x="0" y="0" width="1320" height="684" fill="{BG_CANVAS}"/>
    <rect x="0" y="0" width="1320" height="684" fill="url(#bpGrid)"/>
    <text x="58" y="42" font-size="14" font-weight="800" fill="{TXT_MAIN}" letter-spacing="0.6">SCHÉMA DE PROCÉDÉ INTERACTIF (PFD) · CHAÎNE COMPLÈTE</text>
    <text x="58" y="64" font-size="12" font-weight="600" fill="{TXT_MUTED}">Survoler un courant ou une unité pour les compositions · Cliquer pour inspecter · Molette / glisser pour zoomer</text>
    {''.join(pipes)}
    {mvr_block}
    {''.join(cards)}
    {final_card}
    """

    comp_h = max(int(height or 0), 660)
    default_unit = highlight_unit if highlight_unit else "EVAP"

    html = f"""
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=JetBrains+Mono:wght@600;700;800&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: transparent;
    color: {TXT_MAIN};
    font-family: "Inter", "Segoe UI", sans-serif;
    overflow: hidden;
  }}
  .pfd-shell {{
    height: {comp_h}px;
    background: #0B1626;
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 16px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    box-shadow: 0 12px 34px rgba(0, 0, 0, 0.45);
  }}
  .pfd-toolbar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    padding: 10px 14px;
    background: linear-gradient(90deg, #0E1C2F 0%, #13263E 100%);
    border-bottom: 1px solid rgba(148, 163, 184, 0.16);
  }}
  .pfd-badges {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }}
  .pfd-chip {{
    font-size: 11.5px;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(15, 29, 48, 0.9);
    border: 1px solid rgba(148, 163, 184, 0.24);
    color: {TXT_MAIN};
    font-variant-numeric: tabular-nums;
  }}
  .pfd-chip b {{ color: {GOLD}; }}
  .pfd-chip.mvr-on {{ border-color: {AMBER}; color: #FED7AA; background: rgba(251, 146, 60, 0.14); }}
  .pfd-actions {{
    display: flex;
    gap: 6px;
    align-items: center;
  }}
  .pfd-btn {{
    background: #13263E;
    color: {TXT_MAIN};
    border: 1px solid rgba(148, 163, 184, 0.28);
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 11.5px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.15s ease;
  }}
  .pfd-btn:hover {{
    border-color: {GOLD};
    background: #1B3454;
  }}
  .pfd-btn.active {{
    background: rgba(226, 183, 106, 0.18);
    border-color: {GOLD};
    color: {GOLD};
  }}
  .pfd-stage {{
    position: relative;
    flex: 1;
    min-height: 0;
    background: {BG_CANVAS};
    overflow: hidden;
  }}
  #pfd-svg {{
    width: 100%;
    height: 100%;
    display: block;
    cursor: grab;
    transform-origin: center center;
  }}
  #pfd-svg:active {{ cursor: grabbing; }}
  @keyframes flowDash {{ to {{ stroke-dashoffset: -28; }} }}
  .flow-anim {{ stroke-dasharray: 8 6; animation: flowDash 1.15s linear infinite; }}
  .mvr-anim {{ stroke-dasharray: 10 5; animation: flowDash 0.75s linear infinite; }}
  .paused-anim .flow-anim, .paused-anim .mvr-anim {{ animation-play-state: paused; }}
  .unit-node rect {{ transition: stroke-width 0.15s ease, filter 0.15s ease; }}
  .unit-node:hover rect:first-child {{ stroke-width: 2.8 !important; }}
  .stream-link:hover rect {{ stroke-width: 2 !important; filter: brightness(1.15); }}

  .pfd-tooltip {{
    position: absolute;
    pointer-events: none;
    display: none;
    z-index: 20;
    min-width: 220px;
    max-width: 280px;
    background: rgba(9, 19, 34, 0.96);
    border: 1px solid {GOLD};
    border-radius: 10px;
    padding: 9px 11px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.65);
    backdrop-filter: blur(8px);
    font-size: 11.5px;
    line-height: 1.45;
  }}
  .tt-title {{ font-weight: 800; color: {GOLD}; margin-bottom: 4px; font-size: 12px; }}
  .tt-grid {{ display: grid; grid-template-columns: 1fr auto; gap: 2px 10px; font-family: "JetBrains Mono", monospace; font-size: 11px; }}
  .tt-k {{ color: {TXT_MUTED}; font-family: "Inter", sans-serif; }}
  .tt-v {{ color: {TXT_MAIN}; font-weight: 700; text-align: right; }}

  .pfd-inspector {{
    background: #0D1B2E;
    border-top: 1px solid rgba(148, 163, 184, 0.18);
    padding: 9px 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 12px;
  }}
  .insp-left {{ display: flex; flex-direction: column; gap: 2px; min-width: 260px; flex: 1.4; }}
  .insp-title {{ font-weight: 800; color: {GOLD}; font-size: 12.5px; }}
  .insp-desc {{ color: {TXT_MUTED}; font-size: 11.5px; }}
  .insp-metrics {{ display: flex; flex-wrap: wrap; gap: 8px; flex: 1.6; justify-content: flex-end; }}
  .insp-pill {{
    background: rgba(19, 38, 62, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 8px;
    padding: 4px 9px;
    font-size: 11px;
  }}
  .insp-pill span {{ color: {TXT_MUTED}; margin-right: 4px; }}
  .insp-pill b {{ color: {TXT_MAIN}; font-family: "JetBrains Mono", monospace; }}
</style>
</head>
<body>
<div class="pfd-shell" id="pfd-shell">
  <div class="pfd-toolbar">
    <div class="pfd-badges">
      <div class="pfd-chip">Alim. <b>{r['feed_flow_kg_h']:.1f} kg/h</b></div>
      <div class="pfd-chip">Produit sec <b>{r['dry_product_kg_h']:.2f} kg/h</b></div>
      <div class="pfd-chip">Rendement <b>{r['crystallization_yield_percent']:.1f} %</b></div>
      <div class="pfd-chip {'mvr-on' if mvr_on else ''}">{'⚡ MVR Actif · -' + f"{mvr_data['energy_savings_pct']:.0f}%" if mvr_on else 'Évap. Conventionnelle'}</div>
    </div>
    <div class="pfd-actions">
      <button class="pfd-btn active" id="btn-anim">Flux animés</button>
      <button class="pfd-btn" id="btn-zoom-in">Zoom +</button>
      <button class="pfd-btn" id="btn-zoom-out">Zoom −</button>
      <button class="pfd-btn" id="btn-fit">Ajuster</button>
      <button class="pfd-btn" id="btn-export-svg">Exporter SVG</button>
    </div>
  </div>

  <div class="pfd-stage" id="pfd-stage">
    <svg id="pfd-svg" viewBox="0 0 1320 684" preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg">
      <g id="viewport-g">{svg_inner}</g>
    </svg>
    <div class="pfd-tooltip" id="pfd-tooltip"></div>
  </div>

  <div class="pfd-inspector" id="pfd-inspector"></div>
</div>

<script>
(function() {{
  const DATA = {payload_json};
  const shell = document.getElementById('pfd-shell');
  const stage = document.getElementById('pfd-stage');
  const svg = document.getElementById('pfd-svg');
  const vp = document.getElementById('viewport-g');
  const tt = document.getElementById('pfd-tooltip');
  const insp = document.getElementById('pfd-inspector');

  let scale = 1, tx = 0, ty = 0;
  let dragging = false, sx = 0, sy = 0;

  function applyTransform() {{
    vp.setAttribute('transform', `translate(${{tx}}, ${{ty}}) scale(${{scale}})`);
  }}

  function showInspectorUnit(code) {{
    const u = DATA.units[code] || DATA.units['EVAP'];
    insp.innerHTML = `
      <div class="insp-left">
        <div class="insp-title">${{u.title}}</div>
        <div class="insp-desc">${{u.role}} · <i>${{u.note}}</i></div>
      </div>
      <div class="insp-metrics">
        <div class="insp-pill"><span>Entrée</span><b>${{u.inlet}}</b></div>
        <div class="insp-pill"><span>Sortie</span><b>${{u.outlet}}</b></div>
        <div class="insp-pill"><span>Régime</span><b>${{u.kpi}}</b></div>
      </div>
    `;
  }}

  function showInspectorStream(code) {{
    const st = DATA.streams[code];
    if (!st) return;
    insp.innerHTML = `
      <div class="insp-left">
        <div class="insp-title">${{st.label}}</div>
        <div class="insp-desc">Courant matière sélectionné — composition massique horaire exacte</div>
      </div>
      <div class="insp-metrics">
        <div class="insp-pill"><span>Total</span><b>${{st.total.toFixed(2)}} kg/h</b></div>
        <div class="insp-pill"><span>Eau</span><b>${{st.eau.toFixed(2)}} kg/h</b></div>
        <div class="insp-pill"><span>Lactose</span><b>${{st.lactose.toFixed(2)}} kg/h</b></div>
        <div class="insp-pill"><span>Prot. / Min.</span><b>${{st.proteines.toFixed(2)}} / ${{st.mineraux.toFixed(2)}}</b></div>
        <div class="insp-pill"><span>MS</span><b>${{st.dm_pct.toFixed(2)}} %</b></div>
      </div>
    `;
  }}

  function placeTooltip(e) {{
    const rect = stage.getBoundingClientRect();
    let left = e.clientX - rect.left + 14;
    let top = e.clientY - rect.top + 14;
    if (left + 260 > rect.width) left = e.clientX - rect.left - 255;
    if (top + 150 > rect.height) top = e.clientY - rect.top - 145;
    tt.style.left = Math.max(8, left) + 'px';
    tt.style.top = Math.max(8, top) + 'px';
  }}

  document.querySelectorAll('.stream-link').forEach((el) => {{
    const code = el.getAttribute('data-stream');
    el.addEventListener('mouseenter', (e) => {{
      const st = DATA.streams[code];
      if (!st) return;
      tt.innerHTML = `
        <div class="tt-title">${{st.label}}</div>
        <div class="tt-grid">
          <span class="tt-k">Débit total</span><span class="tt-v">${{st.total.toFixed(2)}} kg/h</span>
          <span class="tt-k">Eau libre</span><span class="tt-v">${{st.eau.toFixed(2)}} kg/h</span>
          <span class="tt-k">Lactose anh.</span><span class="tt-v">${{st.lactose.toFixed(2)}} kg/h</span>
          <span class="tt-k">Protéines</span><span class="tt-v">${{st.proteines.toFixed(2)}} kg/h</span>
          <span class="tt-k">Minéraux</span><span class="tt-v">${{st.mineraux.toFixed(2)}} kg/h</span>
          <span class="tt-k">Matière sèche</span><span class="tt-v">${{st.dm_pct.toFixed(2)}} %</span>
        </div>
      `;
      tt.style.display = 'block';
      placeTooltip(e);
    }});
    el.addEventListener('mousemove', placeTooltip);
    el.addEventListener('mouseleave', () => {{ tt.style.display = 'none'; }});
    el.addEventListener('click', (e) => {{ e.stopPropagation(); showInspectorStream(code); }});
  }});

  document.querySelectorAll('.unit-node').forEach((el) => {{
    const code = el.getAttribute('data-unit');
    el.addEventListener('mouseenter', (e) => {{
      const u = DATA.units[code];
      if (!u) return;
      tt.innerHTML = `
        <div class="tt-title">${{u.title}}</div>
        <div style="color:{TXT_MUTED};margin-bottom:5px;">${{u.role}}</div>
        <div class="tt-grid">
          <span class="tt-k">Sortie</span><span class="tt-v">${{u.outlet}}</span>
          <span class="tt-k">Régime</span><span class="tt-v">${{u.kpi}}</span>
        </div>
      `;
      tt.style.display = 'block';
      placeTooltip(e);
    }});
    el.addEventListener('mousemove', placeTooltip);
    el.addEventListener('mouseleave', () => {{ tt.style.display = 'none'; }});
    el.addEventListener('click', (e) => {{ e.stopPropagation(); showInspectorUnit(code); }});
  }});

  // Zoom & Pan
  svg.addEventListener('wheel', (e) => {{
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.1 : 0.91;
    const next = Math.max(0.75, Math.min(2.6, scale * factor));
    const rect = svg.getBoundingClientRect();
    const mx = ((e.clientX - rect.left) / rect.width) * 1320;
    const my = ((e.clientY - rect.top) / rect.height) * 684;
    tx = mx - (mx - tx) * (next / scale);
    ty = my - (my - ty) * (next / scale);
    scale = next;
    applyTransform();
  }}, {{ passive: false }});

  svg.addEventListener('mousedown', (e) => {{ dragging = true; sx = e.clientX; sy = e.clientY; }});
  window.addEventListener('mouseup', () => {{ dragging = false; }});
  window.addEventListener('mousemove', (e) => {{
    if (!dragging) return;
    const rect = svg.getBoundingClientRect();
    tx += ((e.clientX - sx) / rect.width) * 1320;
    ty += ((e.clientY - sy) / rect.height) * 684;
    sx = e.clientX; sy = e.clientY;
    applyTransform();
  }});

  document.getElementById('btn-zoom-in').addEventListener('click', () => {{
    scale = Math.min(2.6, scale * 1.18);
    tx = 660 - (660 - tx) * 1.18; ty = 342 - (342 - ty) * 1.18;
    applyTransform();
  }});
  document.getElementById('btn-zoom-out').addEventListener('click', () => {{
    scale = Math.max(0.75, scale * 0.85);
    tx = 660 - (660 - tx) * 0.85; ty = 342 - (342 - ty) * 0.85;
    applyTransform();
  }});
  document.getElementById('btn-fit').addEventListener('click', () => {{
    scale = 1; tx = 0; ty = 0; applyTransform();
  }});
  document.getElementById('btn-anim').addEventListener('click', (e) => {{
    e.target.classList.toggle('active');
    shell.classList.toggle('paused-anim');
  }});
  document.getElementById('btn-export-svg').addEventListener('click', () => {{
    const clone = svg.cloneNode(true);
    const blob = new Blob([clone.outerHTML], {{ type: 'image/svg+xml;charset=utf-8' }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'lactosim_pfd_procede.svg';
    a.click();
    URL.revokeObjectURL(url);
  }});

  showInspectorUnit('{default_unit}');
}})();
</script>
</body>
</html>
"""
    components.html(html, height=comp_h + 4, scrolling=False)


def render_equipment_schematic_svg(
    unit_code: str,
    simulation: Dict,
    mvr_data: Dict,
    height: int = 0,
) -> None:
    """
    Affiche la vue en coupe P&ID vectorielle animée et interactive de l'équipement sélectionné,
    sans croisement de tuyauterie ni chevauchement de texte (viewBox 760 x 360).
    """
    s = simulation["streams"]
    r = simulation["results"]
    p = simulation["parameters"]
    mvr_on = bool(mvr_data.get("mvr_enabled", False))

    BG = "#0A1524"
    TXT = "#F1F5F9"
    MUTED = "#94A3B8"
    GOLD = "#E2B76A"
    CYAN = "#38BDF8"
    TEAL = "#2DD4BF"
    AMBER = "#FB923C"
    EMERALD = "#34D399"

    def _badge(x: float, y: float, text: str, col: str, w: float = 172) -> str:
        return f"""
        <rect x="{x - w/2}" y="{y - 14}" width="{w}" height="28" rx="7" fill="#0F1F33" stroke="{col}" stroke-width="1.3"/>
        <text x="{x}" y="{y + 4}" text-anchor="middle" font-size="11.5" font-weight="700" fill="{TXT}" font-family="JetBrains Mono, monospace">{text}</text>
        """

    if unit_code == "WHEY":
        title = "CUVE DE RÉCEPTION & STOCKAGE · LACTOSÉRUM BRUT"
        subtitle = f"Débit : {s['whey'].total_flow:.1f} kg/h  |  MS : {s['whey'].dry_matter_fraction*100:.2f} %  |  T = {p['feed_temperature']:.1f} °C"
        body = f"""
        <rect x="270" y="96" width="220" height="202" rx="22" fill="#122740" stroke="{CYAN}" stroke-width="2.2"/>
        <rect x="278" y="152" width="204" height="138" rx="14" fill="url(#wheyLiq)"/>
        <path d="M 278 154 Q 330 146 380 154 T 482 154" fill="none" stroke="#FEF08A" stroke-width="2"/>
        <rect x="356" y="70" width="48" height="26" rx="5" fill="#1E3A5F" stroke="{GOLD}" stroke-width="1.5"/>
        <text x="380" y="87" text-anchor="middle" font-size="10.5" font-weight="800" fill="{GOLD}">M-101</text>
        <line x1="380" y1="96" x2="380" y2="256" stroke="{TXT}" stroke-width="3"/>
        <line x1="322" y1="246" x2="438" y2="246" stroke="{TXT}" stroke-width="4.5" stroke-linecap="round"/>
        <line x1="40" y1="145" x2="264" y2="145" stroke="{GOLD}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrGold)"/>
        {_badge(145, 114, f"Brut : {s['whey'].total_flow:.1f} kg/h", GOLD, 178)}
        <line x1="490" y1="264" x2="710" y2="264" stroke="{CYAN}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrCyan)"/>
        {_badge(608, 232, f"Vers UF : {s['whey'].total_flow:.1f} kg/h", CYAN, 184)}
        <rect x="312" y="190" width="136" height="26" rx="6" fill="rgba(10,21,36,0.82)" stroke="{GOLD}" stroke-width="1"/>
        <text x="380" y="207" text-anchor="middle" font-size="11" font-weight="700" fill="{GOLD}">TT-101 : {p['feed_temperature']:.1f} °C</text>
        """
    elif unit_code == "UF":
        title = "MODULE D'ULTRAFILTRATION TANGENTIELLE (UF)"
        subtitle = f"Rétention protéines : {p['uf_protein_retention']*100:.1f} %  |  Rétentat WPC : {s['retentate_uf'].total_flow:.2f} kg/h"
        body = f"""
        <rect x="220" y="106" width="320" height="132" rx="18" fill="#112A3A" stroke="{TEAL}" stroke-width="2.4"/>
        <line x1="234" y1="172" x2="526" y2="172" stroke="{TEAL}" stroke-width="4" stroke-dasharray="10 6"/>
        <text x="380" y="144" text-anchor="middle" font-size="12" font-weight="800" fill="{TXT}">Canal Rétentat (Protéines retenues)</text>
        <text x="380" y="206" text-anchor="middle" font-size="12" font-weight="800" fill="{CYAN}">Zone Perméat (Eau + Lactose + Sels)</text>
        <line x1="35" y1="142" x2="214" y2="142" stroke="{GOLD}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrGold)"/>
        {_badge(120, 110, f"Alim. {s['whey'].total_flow:.1f} kg/h", GOLD, 162)}
        <line x1="540" y1="142" x2="720" y2="142" stroke="{TEAL}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrTeal)"/>
        {_badge(635, 110, f"WPC {s['retentate_uf'].total_flow:.2f} kg/h", TEAL, 164)}
        <line x1="380" y1="238" x2="380" y2="306" stroke="{CYAN}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrCyan)"/>
        {_badge(380, 326, f"Perméat UF : {s['permeate_uf'].total_flow:.1f} kg/h", CYAN, 224)}
        """
    elif unit_code == "OI":
        title = f"MODULE D'OSMOSE INVERSE HAUTE PRESSION ({'ACTIVE' if p['ro_enabled'] else 'BYPASS'})"
        subtitle = f"MS sortie OI : {r['ro_dry_matter_percent']:.1f} %  |  Eau extraite à froid : {s['ro_water'].total_flow:.1f} kg/h"
        body = f"""
        <circle cx="165" cy="176" r="28" fill="#173454" stroke="{CYAN}" stroke-width="2.4"/>
        <text x="165" y="181" text-anchor="middle" font-size="12" font-weight="800" fill="{TXT}">P-201</text>
        <line x1="35" y1="176" x2="132" y2="176" stroke="{CYAN}" stroke-width="3" class="flow-anim" marker-end="url(#arrCyan)"/>
        <line x1="193" y1="176" x2="246" y2="176" stroke="{CYAN}" stroke-width="3" class="flow-anim" marker-end="url(#arrCyan)"/>
        {_badge(95, 134, f"UF {s['permeate_uf'].total_flow:.1f} kg/h", CYAN, 150)}
        <rect x="250" y="114" width="276" height="124" rx="44" fill="#0F2942" stroke="{CYAN}" stroke-width="2.4"/>
        <line x1="276" y1="176" x2="500" y2="176" stroke="{GOLD}" stroke-width="2.6" stroke-dasharray="6 4"/>
        <text x="388" y="150" text-anchor="middle" font-size="12" font-weight="800" fill="{TXT}">Membrane spirale ({r['ro_dry_matter_percent']:.1f}% MS)</text>
        <text x="388" y="208" text-anchor="middle" font-size="11.5" font-weight="700" fill="{CYAN}">Osmose inverse · rejet eau pure</text>
        <line x1="526" y1="176" x2="720" y2="176" stroke="{GOLD}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrGold)"/>
        {_badge(630, 134, f"Conc. OI {s['permeate_ro'].total_flow:.1f} kg/h", GOLD, 178)}
        <line x1="388" y1="238" x2="388" y2="306" stroke="{CYAN}" stroke-width="3" class="flow-anim" marker-end="url(#arrCyan)"/>
        {_badge(388, 326, f"Eau pure OI : {s['ro_water'].total_flow:.1f} kg/h", CYAN, 224)}
        """
    elif unit_code == "EVAP":
        title = "ÉVAPORATEUR SOUS VIDE À FLOT TOMBANT" + (" + MVR" if mvr_on else "")
        subtitle = f"P = {p['evap_pressure']:.1f} kPa  |  T_éb = {p['evap_temperature']:.1f} °C  |  MS sortie = {r['concentrate_dry_matter_percent']:.1f} %"
        if mvr_on:
            mvr_loop = f"""
            <path d="M 480 124 L 480 88 L 372 88" fill="none" stroke="{AMBER}" stroke-width="3" class="mvr-anim" marker-end="url(#arrAmber)"/>
            <path d="M 244 88 L 194 88 L 194 218 L 236 218" fill="none" stroke="{AMBER}" stroke-width="3" class="mvr-anim" marker-end="url(#arrAmber)"/>
            <rect x="248" y="64" width="120" height="48" rx="10" fill="#332012" stroke="{AMBER}" stroke-width="2"/>
            <text x="308" y="84" text-anchor="middle" font-size="12" font-weight="900" fill="{AMBER}">MVR K-401</text>
            <text x="308" y="102" text-anchor="middle" font-size="11" font-weight="700" fill="{TXT}" font-family="JetBrains Mono, monospace">{mvr_data['compressor_power_kW']:.1f} kW · COP {mvr_data['cop_mvr']:.1f}</text>
            {_badge(622, 88, f"Économie -{mvr_data['energy_savings_pct']:.0f} %", AMBER, 160)}
            """
        else:
            mvr_loop = f"""
            <line x1="480" y1="124" x2="480" y2="76" stroke="{GOLD}" stroke-width="2.8" class="flow-anim" marker-end="url(#arrGold)"/>
            {_badge(480, 96, f"Vapeur {s['vapor'].total_flow:.1f} kg/h", GOLD, 184)}
            """
        body = f"""
        <rect x="240" y="136" width="112" height="162" rx="10" fill="#231D18" stroke="{GOLD}" stroke-width="2.2"/>
        <line x1="266" y1="148" x2="266" y2="286" stroke="{AMBER}" stroke-width="2.4"/>
        <line x1="296" y1="148" x2="296" y2="286" stroke="{AMBER}" stroke-width="2.4"/>
        <line x1="326" y1="148" x2="326" y2="286" stroke="{AMBER}" stroke-width="2.4"/>
        <text x="296" y="320" text-anchor="middle" font-size="11.5" font-weight="800" fill="{GOLD}">Calandre tubulaire</text>
        <rect x="420" y="124" width="120" height="174" rx="26" fill="#132A42" stroke="{CYAN}" stroke-width="2.2"/>
        <line x1="352" y1="254" x2="414" y2="254" stroke="{TXT}" stroke-width="2.8" marker-end="url(#arrGold)"/>
        <text x="480" y="202" text-anchor="middle" font-size="12" font-weight="800" fill="{TXT}">Séparateur</text>
        <text x="480" y="222" text-anchor="middle" font-size="11" font-weight="700" fill="{CYAN}" font-family="JetBrains Mono, monospace">{s['vapor'].total_flow:.1f} kg/h vap.</text>
        <line x1="32" y1="164" x2="234" y2="164" stroke="{CYAN}" stroke-width="3" class="flow-anim" marker-end="url(#arrCyan)"/>
        {_badge(110, 134, f"Alim. {s['permeate_ro'].total_flow:.1f} kg/h", CYAN, 156)}
        <line x1="540" y1="268" x2="720" y2="268" stroke="{GOLD}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrGold)"/>
        {_badge(635, 236, f"Conc. {s['concentrate'].total_flow:.1f} kg/h", GOLD, 168)}
        {mvr_loop}
        """
    elif unit_code == "CRIST":
        t_str = " → ".join(f"{t:.0f}°C" for t in p["crystallization_temperatures"])
        title = "CRISTALLISOIR REFROIDI À DOUBLE ENVELOPPE"
        subtitle = f"Paliers : {t_str}  |  Cristaux α-monohydratés : {r['crystallized_monohydrate_kg_h']:.2f} kg/h  |  Rend. : {r['crystallization_yield_percent']:.1f} %"
        body = f"""
        <path d="M 250 110 L 510 110 L 510 242 L 380 302 L 250 242 Z" fill="#0F2D3A" stroke="{TEAL}" stroke-width="2.4"/>
        <path d="M 268 118 L 492 118 L 492 234 L 380 286 L 268 234 Z" fill="#13253A" stroke="{CYAN}" stroke-width="2"/>
        <line x1="380" y1="84" x2="380" y2="246" stroke="{TXT}" stroke-width="3.2"/>
        <line x1="316" y1="212" x2="444" y2="212" stroke="{TXT}" stroke-width="4" stroke-linecap="round"/>
        <polygon points="342,238 352,248 342,258 332,248" fill="{GOLD}"/>
        <polygon points="380,252 391,263 380,274 369,263" fill="{GOLD}"/>
        <polygon points="418,238 428,248 418,258 408,248" fill="{GOLD}"/>
        <line x1="35" y1="145" x2="244" y2="145" stroke="{GOLD}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrGold)"/>
        {_badge(132, 114, f"Conc. {s['concentrate'].total_flow:.1f} kg/h", GOLD, 174)}
        <line x1="496" y1="254" x2="720" y2="254" stroke="{GOLD}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrGold)"/>
        {_badge(615, 222, f"Suspension {s['concentrate'].total_flow:.1f} kg/h", GOLD, 194)}
        <text x="380" y="330" text-anchor="middle" font-size="11.5" font-weight="700" fill="{TEAL}">Double enveloppe glycolée ({t_str})</text>
        """
    elif unit_code == "SEP":
        title = "CENTRIFUGEUSE DÉCANTEUSE · SÉPARATION SOLIDE / LIQUIDE"
        subtitle = f"Gâteau humide : {s['cake'].total_flow:.2f} kg/h  |  Liqueur mère : {s['mother_liquor'].total_flow:.2f} kg/h"
        body = f"""
        <circle cx="380" cy="186" r="84" fill="#132942" stroke="{CYAN}" stroke-width="2.6"/>
        <circle cx="380" cy="186" r="60" fill="#0B192B" stroke="{GOLD}" stroke-width="7" stroke-dasharray="14 6"/>
        <circle cx="380" cy="186" r="26" fill="#1D3E63" stroke="{TXT}" stroke-width="1.5"/>
        <text x="380" y="191" text-anchor="middle" font-size="12" font-weight="800" fill="{TXT}">ω tr/min</text>
        <line x1="35" y1="186" x2="290" y2="186" stroke="{GOLD}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrGold)"/>
        {_badge(152, 154, f"Susp. {s['concentrate'].total_flow:.1f} kg/h", GOLD, 180)}
        <line x1="464" y1="162" x2="720" y2="162" stroke="{TEAL}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrTeal)"/>
        {_badge(606, 130, f"Gâteau {s['cake'].total_flow:.2f} kg/h", TEAL, 180)}
        <line x1="380" y1="270" x2="380" y2="314" stroke="{AMBER}" stroke-width="3" class="flow-anim" marker-end="url(#arrAmber)"/>
        {_badge(380, 332, f"Liqueur mère : {s['mother_liquor'].total_flow:.2f} kg/h", AMBER, 240)}
        """
    else:  # DRY
        title = "SÉCHEUR À LIT FLUIDISÉ DOUX · α-LACTOSE MONOHYDRATÉ"
        subtitle = f"Produit sec : {s['dry_product'].total_flow:.2f} kg/h  |  Pureté sèche : {r['crystal_purity_dry_percent']:.1f} %"
        body = f"""
        <rect x="260" y="114" width="240" height="160" rx="16" fill="#1F242D" stroke="{GOLD}" stroke-width="2.4"/>
        <line x1="268" y1="226" x2="492" y2="226" stroke="{CYAN}" stroke-width="3" stroke-dasharray="6 4"/>
        <text x="380" y="170" text-anchor="middle" font-size="13" font-weight="800" fill="{TXT}">Lit fluidisé doux</text>
        <text x="380" y="194" text-anchor="middle" font-size="11.5" font-weight="700" fill="{GOLD}">Eau évaporée : {s['dryer_vapor'].total_flow:.2f} kg/h</text>
        <line x1="380" y1="318" x2="380" y2="278" stroke="{AMBER}" stroke-width="3" class="flow-anim" marker-end="url(#arrAmber)"/>
        {_badge(510, 316, "Air chaud sec filtré", AMBER, 174)}
        <line x1="380" y1="114" x2="380" y2="70" stroke="{CYAN}" stroke-width="3" class="flow-anim" marker-end="url(#arrCyan)"/>
        {_badge(545, 86, f"Buées {s['dryer_vapor'].total_flow:.2f} kg/h", CYAN, 176)}
        <line x1="35" y1="194" x2="254" y2="194" stroke="{GOLD}" stroke-width="3.2" class="flow-anim" marker-end="url(#arrGold)"/>
        {_badge(140, 162, f"Gâteau {s['cake'].total_flow:.2f} kg/h", GOLD, 174)}
        <line x1="500" y1="194" x2="720" y2="194" stroke="{EMERALD}" stroke-width="3.6" class="flow-anim" marker-end="url(#arrEmerald)"/>
        {_badge(618, 162, f"Produit {s['dry_product'].total_flow:.2f} kg/h", EMERALD, 186)}
        """

    comp_h = max(int(height or 0), 375)
    html = f"""
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@600;700;800&family=JetBrains+Mono:wght@600;700;800&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: transparent; font-family: "Inter", "Segoe UI", sans-serif; overflow: hidden; }}
  .eq-wrap {{
    height: {comp_h}px;
    background: {BG};
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 14px;
    padding: 8px;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.4);
  }}
  svg {{ width: 100%; height: 100%; display: block; }}
  @keyframes flowDash {{ to {{ stroke-dashoffset: -28; }} }}
  .flow-anim {{ stroke-dasharray: 8 6; animation: flowDash 1.1s linear infinite; }}
  .mvr-anim {{ stroke-dasharray: 10 5; animation: flowDash 0.75s linear infinite; }}
</style>
</head>
<body>
<div class="eq-wrap">
  <svg viewBox="0 0 760 356" preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <pattern id="eqGrid" width="24" height="24" patternUnits="userSpaceOnUse">
        <circle cx="12" cy="12" r="0.8" fill="#334E6F" fill-opacity="0.45"/>
      </pattern>
      <linearGradient id="wheyLiq" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#FDE68A" stop-opacity="0.85"/>
        <stop offset="100%" stop-color="#D97706" stop-opacity="0.72"/>
      </linearGradient>
      <marker id="arrGold" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{GOLD}"/></marker>
      <marker id="arrCyan" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{CYAN}"/></marker>
      <marker id="arrTeal" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{TEAL}"/></marker>
      <marker id="arrAmber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{AMBER}"/></marker>
      <marker id="arrEmerald" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="{EMERALD}"/></marker>
    </defs>
    <rect x="0" y="0" width="760" height="356" rx="10" fill="{BG}"/>
    <rect x="0" y="0" width="760" height="356" rx="10" fill="url(#eqGrid)"/>
    <text x="22" y="28" font-size="13.5" font-weight="800" fill="{TXT}" letter-spacing="0.4">{title}</text>
    <text x="22" y="48" font-size="11.5" font-weight="600" fill="{MUTED}" font-family="JetBrains Mono, monospace">{subtitle}</text>
    {body}
  </svg>
</div>
</body>
</html>
"""
    components.html(html, height=comp_h + 4, scrolling=False)
