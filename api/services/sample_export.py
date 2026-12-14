"""Exports the sample matrix shown in the request form, saved or not, to PDF or Excel."""

import re
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image, LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

BASE_COLUMNS = (
    ("borehole", "Calicata / sondaje", 62),
    ("client_code", "Muestra", 62),
    ("depth_from", "Prof. inicial (m)", 40),
    ("depth_to", "Prof. final (m)", 40),
    ("material", "Tipo de muestra", 42),
    ("sampled_date", "Fecha muestreo", 48),
    ("sampled_time", "Hora (Lima)", 32),
    ("quantity", "Recipientes", 48),
    ("weight", "Peso (kg)", 36),
    ("easting", "Coordenadas Este", 56),
    ("northing", "Coordenadas Norte", 56),
)
NUMERIC = {"depth_from", "depth_to", "quantity", "weight", "easting", "northing"}
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
NUMBER = re.compile(r"^-?\d{1,15}(\.\d{1,10})?$")
ISO_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
ROW_WIDTH, ASSAY_WIDTH, NOTES_WIDTH, MARGIN = 22, 48, 92, 24
# The catalog starts every assay with this placeholder; it is not a real method.
PLACEHOLDER_METHOD = "por confirmar con laboratorio"


def known_method(method):
    text = clean(method).strip()
    return "" if text.lower() == PLACEHOLDER_METHOD else text


def clean(value):
    return CONTROL.sub("", str(value or ""))


def shown(key, value):
    value = clean(value)
    if key == "sampled_date" and (match := ISO_DATE.match(value)):
        return f"{match[3]}/{match[2]}/{match[1]}"
    if key == "sampled_time":
        return value[:5]
    return value


def generated_at():
    return datetime.now(ZoneInfo("America/Lima")).strftime("%d/%m/%Y %H:%M")


def heading(data):
    parts = [data.code or "Solicitud sin enviar", data.project or "Cliente externo"]
    location = ", ".join(x for x in (data.district, data.province, data.department) if x)
    return " · ".join(parts + ([location] if location else []))


def marks(data, assays):
    """Rows of booleans per assay column plus the count of samples per assay."""
    selected = [{str(a) for a in s.assay_ids} for s in data.samples]
    counts = [sum(str(a["id"]) in chosen for chosen in selected) for a in assays]
    return selected, counts


def render_pdf(data, assays):
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=styles["BodyText"], fontSize=7, leading=8.6)
    head = ParagraphStyle("head", parent=cell, fontName="Helvetica-Bold")
    method = ParagraphStyle(
        "method", parent=cell, fontName="Helvetica-Oblique", textColor=colors.HexColor("#647087")
    )

    def p(value, style=cell):
        return Paragraph(escape(clean(value)).replace("\n", "<br/>"), style)

    widths = [ROW_WIDTH, *(w for _, _, w in BASE_COLUMNS), *(ASSAY_WIDTH for _ in assays), NOTES_WIDTH]
    needed = sum(widths)
    page = landscape(A4) if needed <= landscape(A4)[0] - 2 * MARGIN else landscape(A3)
    scale = min(1, (page[0] - 2 * MARGIN) / needed)
    widths = [w * scale for w in widths]
    if scale < 1:
        for style in (cell, head, method):
            style.fontSize, style.leading = max(5, 7 * scale), max(6, 8.6 * scale)

    header = [p("N°", head), *(p(label, head) for _, label, _ in BASE_COLUMNS)]
    header += [
        [p(a["name"], head), *([p(known_method(a["method"]), method)] if known_method(a["method"]) else [])]
        for a in assays
    ]
    header.append(p("Observaciones", head))
    selected, counts = marks(data, assays)
    body = []
    for index, (sample, chosen) in enumerate(zip(data.samples, selected), start=1):
        body.append(
            [
                p(index),
                *(p(shown(key, getattr(sample, key))) for key, _, _ in BASE_COLUMNS),
                *(p("X" if str(a["id"]) in chosen else "") for a in assays),
                p(sample.notes),
            ]
        )
    if not body:
        body.append([p("Sin muestras registradas.")] + [""] * (len(header) - 1))
    footer = [p("Ensayos por tipo", head)] + [""] * len(BASE_COLUMNS)
    footer += [p(c, head) for c in counts] + [p(f"Total: {sum(counts)}", head)]

    table = LongTable([header, *body, footer], colWidths=widths, repeatRows=1)
    first_assay = 1 + len(BASE_COLUMNS)
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d9c7cc")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#fbe8ec")),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#faf4f5")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (first_assay, 1), (first_assay + len(assays) - 1, -1), "CENTER"),
                ("SPAN", (0, -1), (len(BASE_COLUMNS), -1)),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    stream = BytesIO()
    doc = SimpleDocTemplate(
        stream, pagesize=page, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=22, bottomMargin=32
    )
    logo = Path(__file__).resolve().parents[1] / "data" / "logo.png"
    parts = [Image(str(logo), width=120, height=36, hAlign="LEFT")] if logo.exists() else []
    parts += [
        Paragraph("MUESTRAS Y ENSAYOS", styles["Heading2"]),
        p(heading(data) + " · Generado: " + generated_at() + " (Lima)"),
        Spacer(1, 8),
        table,
    ]

    def page_footer(canvas, document):
        canvas.setFont("Helvetica", 8)
        canvas.drawString(MARGIN, 16, "Lara Consulting · Laboratorio Lurín")
        canvas.drawRightString(page[0] - MARGIN, 16, f"Página {document.page}")

    doc.build(parts, onFirstPage=page_footer, onLaterPages=page_footer)
    return stream.getvalue()


def column(index):
    name = ""
    while index:
        index, rest = divmod(index - 1, 26)
        name = chr(65 + rest) + name
    return name


def xlsx_cell(ref, value, style=0, numeric=False):
    value = clean(value)
    attr = f' s="{style}"' if style else ""
    if numeric and NUMBER.match(value):
        return f'<c r="{ref}"{attr}><v>{value}</v></c>'
    # Inline strings are never evaluated, so values starting with "=" stay as text.
    return f'<c r="{ref}"{attr} t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>'


def render_xlsx(data, assays):
    selected, counts = marks(data, assays)
    labels = ["N°", *(label for _, label, _ in BASE_COLUMNS)]
    labels += [
        a["name"] + (f"\n{known_method(a['method'])}" if known_method(a["method"]) else "") for a in assays
    ]
    labels.append("Observaciones")
    sheet_rows = [
        [("MUESTRAS Y ENSAYOS", 1, False)],
        [(heading(data) + " · Generado: " + generated_at() + " (Lima)", 0, False)],
        [],
        [(label, 2, False) for label in labels],
    ]
    for index, (sample, chosen) in enumerate(zip(data.samples, selected), start=1):
        sheet_rows.append(
            [
                (index, 0, True),
                *((shown(key, getattr(sample, key)), 0, key in NUMERIC) for key, _, _ in BASE_COLUMNS),
                *(("X" if str(a["id"]) in chosen else "", 3, False) for a in assays),
                (sample.notes, 4, False),
            ]
        )
    sheet_rows.append(
        [("Ensayos por tipo", 1, False)]
        + [("", 0, False)] * len(BASE_COLUMNS)
        + [(c, 1, True) for c in counts]
        + [(f"Total: {sum(counts)}", 1, False)]
    )
    xml_rows = []
    for number, cells in enumerate(sheet_rows, start=1):
        content = "".join(
            xlsx_cell(f"{column(i)}{number}", value, style, numeric)
            for i, (value, style, numeric) in enumerate(cells, start=1)
        )
        xml_rows.append(f'<row r="{number}">{content}</row>')
    widths = [6, *(max(12, len(label) + 2) for _, label, _ in BASE_COLUMNS), *(18 for _ in assays), 40]
    cols = "".join(
        f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths, start=1)
    )
    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView workbookViewId="0"><pane ySplit="4" topLeftCell="A5" activePane="bottomLeft"'
        ' state="frozen"/></sheetView></sheetViews>'
        f"<cols>{cols}</cols><sheetData>{''.join(xml_rows)}</sheetData></worksheet>"
    )
    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2"><font><sz val="10"/><name val="Calibri"/></font>'
        '<font><b/><sz val="10"/><name val="Calibri"/></font></fonts>'
        '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFBE8EC"/></patternFill></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="5"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1">'
        '<alignment wrapText="1" vertical="top"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1">'
        '<alignment horizontal="center"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1">'
        '<alignment wrapText="1" vertical="top"/></xf></cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'
    )
    parts = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml"'
            ' ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml"'
            ' ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml"'
            ' ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>'
        ),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1"'
            ' Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"'
            ' Target="xl/workbook.xml"/></Relationships>'
        ),
        "xl/workbook.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
            ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Muestras" sheetId="1" r:id="rId1"/></sheets></workbook>'
        ),
        "xl/_rels/workbook.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1"'
            ' Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"'
            ' Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2"'
            ' Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles"'
            ' Target="styles.xml"/></Relationships>'
        ),
        "xl/worksheets/sheet1.xml": sheet,
        "xl/styles.xml": styles,
    }
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in parts.items():
            archive.writestr(name, content)
    return stream.getvalue()
