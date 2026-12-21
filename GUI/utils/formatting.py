"""
Utilitaires de formatage scientifique, construction de tableaux de bilans
et exportation CSV / Excel (.xlsx) / HTML sans dépendance bloquante.
"""

from io import BytesIO
from typing import Dict, Mapping, Union
from xml.sax.saxutils import escape
import zipfile

import pandas as pd


COMPONENT_LABELS = {
    "eau": "Eau (kg/h)",
    "lactose": "Lactose anhydre (kg/h)",
    "proteines": "Protéines (kg/h)",
    "mineraux": "Minéraux (kg/h)",
}

STREAM_LABELS = {
    "whey": "Lactosérum brut (WHEY)",
    "retentate_uf": "Rétentat UF (protéines)",
    "permeate_uf": "Perméat UF",
    "ro_water": "Perméat eau OI",
    "permeate_ro": "Concentré OI (Perméat RO)",
    "vapor": "Vapeur évaporateur",
    "concentrate": "Concentré évaporateur",
    "cake": "Gâteau humide",
    "mother_liquor": "Liqueur mère",
    "dry_product": "Produit sec final",
    "dryer_vapor": "Vapeur sécheur",
}

BALANCE_LABELS = {
    "ultrafiltration": "Ultrafiltration (UF)",
    "reverse_osmosis": "Osmose inverse (OI)",
    "evaporation": "Évaporation sous vide",
    "crystallization": "Cristallisation + séparation",
    "drying": "Séchage du gâteau",
    "global": "Enveloppe globale du procédé",
}


def fmt_num(value: float, decimals: int = 2) -> str:
    """Formate un nombre avec séparateur décimal point et espaces fines."""
    return f"{value:,.{decimals}f}".replace(",", " ")


def streams_to_dataframe(streams: Mapping) -> pd.DataFrame:
    """Convertit les courants Stream en DataFrame détaillé avec unités."""
    rows = []
    for key, stream in streams.items():
        total = stream.total_flow
        rows.append(
            {
                "Code courant": stream.name,
                "Désignation": STREAM_LABELS.get(key, key),
                "Débit total (kg/h)": round(total, 4),
                "Eau (kg/h)": round(stream.flows["eau"], 4),
                "Lactose anhydre (kg/h)": round(stream.flows["lactose"], 4),
                "Protéines (kg/h)": round(stream.flows["proteines"], 4),
                "Minéraux (kg/h)": round(stream.flows["mineraux"], 4),
                "Matière sèche (kg/h)": round(stream.dry_matter_flow, 4),
                "Taux MS (%)": round(stream.dry_matter_fraction * 100.0, 2),
            }
        )
    return pd.DataFrame(rows)


def balances_to_dataframe(balances: Mapping) -> pd.DataFrame:
    """Convertit les bilans matière par étape et global en DataFrame."""
    rows = []
    for stage, bal in balances.items():
        comp_err = bal["component_errors_kg_h"]
        rows.append(
            {
                "Opération": BALANCE_LABELS.get(stage, stage),
                "Entrée totale (kg/h)": round(bal["inlet_kg_h"], 4),
                "Sortie totale (kg/h)": round(bal["outlet_kg_h"], 4),
                "Écart global (kg/h)": float(f"{bal['error_kg_h']:.3e}"),
                "Erreur relative (%)": float(f"{bal['relative_error_percent']:.3e}"),
                "Err. Eau (kg/h)": float(f"{comp_err['eau']:.3e}"),
                "Err. Lactose (kg/h)": float(f"{comp_err['lactose']:.3e}"),
                "Err. Protéines (kg/h)": float(f"{comp_err['proteines']:.3e}"),
                "Err. Minéraux (kg/h)": float(f"{comp_err['mineraux']:.3e}"),
                "Statut": "Équilibré" if bal["is_balanced"] else "Déséquilibre",
            }
        )
    return pd.DataFrame(rows)


def results_to_dataframe(results: Mapping) -> pd.DataFrame:
    """Convertit le dictionnaire results d'une simulation en tableau lisible."""
    rows = [
        {"Indicateur": k, "Valeur": v}
        for k, v in results.items()
    ]
    return pd.DataFrame(rows)


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Exporte un DataFrame en CSV UTF-8 avec BOM pour compatibilité Excel."""
    return df.to_csv(index=False, sep=";").encode("utf-8-sig")


def _col_letter(idx_1based: int) -> str:
    """Convertit un index de colonne (1-based) en référence Excel (A, B, ..., AA)."""
    letters = []
    n = idx_1based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        letters.append(chr(65 + rem))
    return "".join(reversed(letters))


def _dataframe_to_sheet_xml(df: pd.DataFrame) -> str:
    """Génère le XML d'une feuille Excel (inlineStr / valeurs numériques)."""
    lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        "<sheetData>",
    ]

    # En-têtes (ligne 1)
    lines.append('<row r="1">')
    for col_idx, col_name in enumerate(df.columns, start=1):
        ref = f"{_col_letter(col_idx)}1"
        text = escape(str(col_name))
        lines.append(
            f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>'
        )
    lines.append("</row>")

    # Lignes de données
    for row_idx, (_, row) in enumerate(df.iterrows(), start=2):
        lines.append(f'<row r="{row_idx}">')
        for col_idx, val in enumerate(row.tolist(), start=1):
            ref = f"{_col_letter(col_idx)}{row_idx}"
            if pd.isna(val):
                continue
            if isinstance(val, bool):
                lines.append(f'<c r="{ref}" t="b"><v>{1 if val else 0}</v></c>')
            elif isinstance(val, (int, float)):
                lines.append(f'<c r="{ref}"><v>{val}</v></c>')
            else:
                text = escape(str(val))
                lines.append(
                    f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>'
                )
        lines.append("</row>")

    lines.append("</sheetData></worksheet>")
    return "".join(lines)


def _sanitize_sheet_name(name: str, existing: set) -> str:
    """Normalise un nom d'onglet Excel (<= 31 caractères, sans : \\ / ? * [ ])."""
    cleaned = "".join(c if c not in ':\\/?*[]' else "_" for c in name).strip()
    cleaned = (cleaned or "Sheet")[:31]
    base = cleaned
    counter = 1
    while cleaned in existing:
        suffix = f"_{counter}"
        cleaned = f"{base[:31 - len(suffix)]}{suffix}"
        counter += 1
    existing.add(cleaned)
    return cleaned


def to_xlsx_bytes(sheets: Union[pd.DataFrame, Dict[str, pd.DataFrame]]) -> bytes:
    """
    Exporte un ou plusieurs DataFrames vers un classeur Excel (.xlsx) valide.
    Utilise openpyxl s'il est disponible, sinon un générateur OOXML pur Python.
    """
    sheet_dict = {"Données": sheets} if isinstance(sheets, pd.DataFrame) else dict(sheets)

    try:
        import openpyxl  # noqa: F401

        buf = BytesIO()
        used_names = set()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            for name, df in sheet_dict.items():
                safe_name = _sanitize_sheet_name(name, used_names)
                df.to_excel(writer, sheet_name=safe_name, index=False)
        return buf.getvalue()
    except ImportError:
        pass

    buf = BytesIO()
    used_names = set()
    normalized_sheets = [
        (_sanitize_sheet_name(name, used_names), df)
        for name, df in sheet_dict.items()
    ]

    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        content_types_overrides = [
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        ]
        workbook_sheets = []
        workbook_rels = []

        for idx, (sheet_name, df) in enumerate(normalized_sheets, start=1):
            sheet_path = f"xl/worksheets/sheet{idx}.xml"
            zf.writestr(sheet_path, _dataframe_to_sheet_xml(df))
            content_types_overrides.append(
                f'<Override PartName="/{sheet_path}" '
                'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            )
            workbook_sheets.append(
                f'<sheet name="{escape(sheet_name)}" sheetId="{idx}" r:id="rId{idx}"/>'
            )
            workbook_rels.append(
                f'<Relationship Id="rId{idx}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                f'Target="worksheets/sheet{idx}.xml"/>'
            )

        content_types_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            + "".join(content_types_overrides)
            + "</Types>"
        )
        root_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/>'
            "</Relationships>"
        )
        workbook_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<sheets>{"".join(workbook_sheets)}</sheets></workbook>'
        )
        workbook_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(workbook_rels)
            + "</Relationships>"
        )

        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml)

    return buf.getvalue()


def fig_to_html_bytes(fig) -> bytes:
    """Exporte une figure Plotly en HTML interactif autonome."""
    return fig.to_html(include_plotlyjs="cdn", full_html=True).encode("utf-8")
