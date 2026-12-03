from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    CondPageBreak,
    Image,
    KeepTogether,
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

BRAND = colors.HexColor("#9e2032")
PALE = colors.HexColor("#f9e8ec")
INK = colors.HexColor("#253046")
MAP = "https://www.google.com/maps?q=-12.270035,-76.821993"


def pct(fraction):
    return format((Decimal(fraction) * 100).normalize(), "f") + " %"


def usd(value):
    return f"{Decimal(value):,.2f}"


def format_date(value):
    return (
        value.strftime("%d/%m/%Y")
        if isinstance(value, date)
        else date.fromisoformat(value).strftime("%d/%m/%Y")
    )


def render(view, rules, bank_accounts):
    stream = BytesIO()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("Text", fontName="Helvetica", fontSize=9, leading=12.8, textColor=INK))
    styles.add(ParagraphStyle("Cell", parent=styles["Text"], fontSize=8.5, leading=11))
    styles.add(ParagraphStyle("TableHead", parent=styles["Cell"], fontName="Helvetica-Bold", textColor=BRAND))
    styles.add(
        ParagraphStyle(
            "Section",
            parent=styles["Heading2"],
            fontSize=11,
            textColor=BRAND,
            spaceBefore=15,
            spaceAfter=6,
            keepWithNext=True,
        )
    )
    styles["Title"].textColor = BRAND
    styles.add(ParagraphStyle("TableSection", parent=styles["Section"], keepWithNext=False))

    def p(value, style="Text"):
        return Paragraph(
            escape(str(value if value not in (None, "") else "—")).replace("\n", "<br/>"), styles[style]
        )

    def table(items, widths, heading=False):
        grid = LongTable(items, colWidths=widths, repeatRows=int(heading), hAlign="LEFT")
        commands = [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#f8f8fa")]),
            ("LINEBELOW", (0, -1), (-1, -1), 0.35, colors.HexColor("#d6c8cd")),
        ]
        if heading:
            commands.append(("BACKGROUND", (0, 0), (-1, 0), PALE))
        grid.setStyle(TableStyle(commands))
        return grid

    code = view["quote_code"]
    revision = view["revision"]
    h = view["header"]
    doc = SimpleDocTemplate(
        stream,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=55,
        bottomMargin=43,
        title=f"Cotización {code} · R{revision}",
        author="Lara Consulting",
    )
    width = doc.width - 12
    logo = Path(__file__).resolve().parents[1] / "data" / "logo.png"
    parts = [Image(str(logo), width=125, height=37, hAlign="LEFT")] if logo.exists() else []
    parts += [
        p(f"Cotización {code}", "Title"),
        p("Lara Consulting & Engineering S.A.C. · RUC 20601669626 · Lurín, Lima"),
        Spacer(1, 9),
    ]
    info = [
        ("Cliente", h["customer"]),
        ("RUC", h["tax_id"]),
        ("Atención", h["contact"]),
        ("Cargo / correo", " · ".join(v for v in (h["job_title"], h["email"]) if v)),
        ("Proyecto / referencia", h["reference"]),
        ("Solicitud del cliente", h["customer_request"]),
        ("Fecha de emisión", format_date(h["issue_date"])),
        (
            "Vigencia de la oferta",
            f"{rules['vigencia_dias']} días calendario · hasta {format_date(view['valid_until'])}",
        ),
        ("Moneda", "Dólares americanos (USD)"),
        ("Elaborado por", h["prepared_by"]),
        ("Aprobado por", h["approved_by"]),
    ]
    parts.append(
        table([[p(k, "TableHead"), p(" ".join(v.split()), "Cell")] for k, v in info], [115, width - 115])
    )
    for kind, title in [
        ("ASSAY", "1. Ensayos cotizados"),
        ("SERVICE", "2. Preparación, manejo y disposición de muestras"),
    ]:
        heading = [
            "Ítem",
            "Código",
            "Ensayo" if kind == "ASSAY" else "Concepto",
            *(["Unidad"] if kind == "SERVICE" else []),
            "Cant.",
            "P. unitario",
            "Importe",
        ]
        grid = [[p(label, "TableHead") for label in heading]]
        for i, line in enumerate(view["lines"], 1):
            if line["kind"] != kind:
                continue
            desc = " ".join(line["description"].split())
            if line["method"]:
                desc += "\n" + " ".join(line["method"].split())
            if line["code"] == "EXT":
                desc += "\nServicio tercerizado — ver punto 7.5"
            cols = [
                i,
                line["code"],
                desc,
                *([line["unit"]] if kind == "SERVICE" else []),
                line["quantity"],
                usd(line["unit_price"]),
                usd(line["amount"]),
            ]
            grid.append([p(x, "Cell") for x in cols])
        if len(grid) == 1:
            parts.extend([p(title, "Section"), p("Sin partidas de este tipo.")])
        else:
            fixed = [32, 59, *([58] if kind == "SERVICE" else []), 42, 73, 74]
            widths = [*fixed[:2], width - sum(fixed), *fixed[2:]]
            _, first_rows = table(grid[:2], widths, heading=True).wrap(width, A4[1])
            parts.extend([CondPageBreak(first_rows + 40), p(title, "TableSection")])
            parts.append(table(grid, widths, heading=True))

    totals = [
        ("Subtotal ensayos", "subtotal_assays"),
        ("Subtotal preparación y manejo", "subtotal_services"),
        ("Subtotal sin IGV", "subtotal"),
        (f"IGV ({pct(rules['igv'])})", "tax"),
        ("Total a pagar (USD, IGV incluido)", "total"),
    ]
    parts += [
        Spacer(1, 8),
        KeepTogether(
            [
                table(
                    [[p(label, "TableHead"), p(usd(view[key]), "Cell")] for label, key in totals],
                    [width - 95, 95],
                )
            ]
        ),
        Spacer(1, 5),
        p(
            "Los conceptos del cuadro 2 son necesarios para ejecutar los ensayos cotizados y forman parte indivisible "
            "del alcance. El precio ofertado corresponde al conjunto y no admite la supresión parcial de líneas."
        ),
        p("3. Muestra requerida", "Section"),
        table(
            [
                [
                    p(x, "TableHead")
                    for x in ("N° de muestras", "Masa mínima seca por muestra (kg)", "Masa total (kg)")
                ],
                [
                    p(x, "Cell")
                    for x in (h["sample_count"], f"{h['mass_per_sample']:.1f}", f"{view['total_mass']:.1f}")
                ],
            ],
            [95, width - 195, 100],
            heading=True,
        ),
        Spacer(1, 5),
        p(
            "La identificación, procedencia y trazabilidad de cada muestra se consignan en la cadena de custodia "
            "emitida por el cliente. Las muestras deben remitirse en envases cerrados que eviten pérdida de humedad "
            "y contaminación cruzada. Máximo 25 kg por envase."
        ),
        p(
            "Si el material recibido es menor a la masa indicada, el laboratorio comunicará por escrito qué ensayos "
            "no pueden ejecutarse. El material adicional que se remita con posterioridad reinicia el cómputo del plazo "
            "para los ensayos afectados."
        ),
        Spacer(1, 6),
        p("Envío de muestras", "TableHead"),
        p(
            "Laboratorio de Lara Consulting & Engineering S.A.C. · Urbanización Lúcumo, Avenida El Tesoro II Etapa, "
            "Mz. A1 Lote 15, Lurín, Lima. Recepción de lunes a viernes de 08:00 a 12:00 y 13:00 a 16:00 horas. "
            "Coordinar la recepción con al menos 24 horas de anticipación."
        ),
        Paragraph(f'<a href="{MAP}" color="#9e2032">Abrir la ubicación en Google Maps</a>', styles["Text"]),
    ]
    qr = QrCodeWidget(MAP)
    x1, y1, x2, y2 = qr.getBounds()
    size = 47
    drawing = Drawing(size, size, transform=[size / (x2 - x1), 0, 0, size / (y2 - y1), 0, 0])
    drawing.add(qr)
    parts.append(drawing)
    parts += [
        p("4. Plazo de entrega", "Section"),
        p(
            f"Plazo estimado: {h['declared_days']} días hábiles, computados desde el día hábil siguiente al "
            "cumplimiento de las condiciones de inicio. Días hábiles son de lunes a viernes, excluyendo feriados. "
            "El plazo incluye la revisión y emisión del informe."
        ),
        p(
            "Condiciones de inicio: aceptación escrita de esta cotización y orden de servicio, recepción conforme "
            "y suficiente de la totalidad de las muestras, instrucciones técnicas completas y abono del anticipo "
            "pactado. El laboratorio confirmará por escrito el cumplimiento de estas condiciones e informará la fecha "
            "de inicio programada."
        ),
        p(
            "El plazo corresponde exclusivamente al alcance cotizado y está sujeto a confirmación de disponibilidad "
            "de equipos al momento de la aceptación. Muestras no conformes, información pendiente, ampliaciones del "
            "alcance o verificaciones técnicas adicionales pueden modificarlo. En tal caso se comunicará la causa, "
            "el trabajo afectado y la nueva estimación. Una fecha fija de entrega requiere acuerdo expreso por escrito."
        ),
        p("5. Forma de pago", "Section"),
        p(
            f"{pct(rules['anticipo'])} de anticipo contra aceptación u orden de servicio. Saldo contra entrega "
            f"del informe, pagadero en {rules['pago_dias']} días calendario desde la recepción de la factura electrónica."
        ),
        p(
            "Medio de pago: transferencia bancaria a las cuentas indicadas. No se aceptan pagos en efectivo ni a "
            "cuentas distintas de las de esta cotización. Si el pago se efectúa en soles, se aplicará el tipo de cambio "
            "venta publicado por la SBS en la fecha de pago. La factura electrónica se emite a nombre del cliente "
            "indicado en el encabezado."
        ),
        p(
            "Sin orden de servicio aceptada y sin el anticipo abonado, el servicio no se inicia y las muestras "
            "permanecen en custodia sin ser procesadas."
        ),
        Spacer(1, 6),
        table(
            [
                [p(x, "TableHead") for x in ("Banco", "Tipo de cuenta", "N° de cuenta", "CCI")],
                *[
                    [p(a[k], "Cell") for k in ("bank", "account_type", "account", "cci")]
                    for a in bank_accounts
                ],
            ],
            [99, 109, 112, width - 320],
            heading=True,
        ),
        p("6. Exclusiones", "Section"),
    ]
    exclusions = [
        "Muestreo en campo, transporte, embalaje y seguro de las muestras hasta el laboratorio. La representatividad "
        "del material es responsabilidad del cliente.",
        "Los precios unitarios excluyen IGV. El cuadro de totales incluye el IGV aplicable. No incluye otros tributos, "
        "aranceles ni retenciones aplicables.",
        "Ensayos de repetición originados por muestra insuficiente, no representativa, mal rotulada o deteriorada en tránsito.",
        "Interpretación de resultados, modelamiento, análisis de estabilidad, diseño o cualquier otro servicio de ingeniería. "
        "El laboratorio entrega datos de ensayo y no emite opiniones ni interpretaciones sobre los resultados.",
        f"Almacenamiento de muestras más allá de {rules['custodia_dias']} días calendario desde la emisión del informe, "
        "así como su devolución al cliente.",
        "Ensayos, parámetros, puntos de medición o condiciones de ensayo no listados en los cuadros de los puntos 1 y 2, "
        "incluidas las repeticiones solicitadas por el cliente.",
        "Informes en formato distinto al estándar del laboratorio o en idioma distinto al pactado.",
        "Visitas a obra, reuniones presenciales fuera de las instalaciones de Lurín, participación en auditorías del cliente "
        "y atención fuera del horario de lunes a viernes de 08:00 a 12:00 y de 13:00 a 16:00 horas.",
    ]
    for exclusion in exclusions:
        parts.extend([p("• " + exclusion), Spacer(1, 3)])
    parts.append(p("7. Condiciones generales", "Section"))
    conditions = [
        "7.1 Aceptación. Esta cotización se perfecciona con la emisión de la orden de servicio del cliente, o con la "
        "devolución de este documento firmado. La aceptación implica conocimiento y conformidad con las exclusiones y "
        "condiciones aquí establecidas.",
        "7.2 Muestras. Deben remitirse rotuladas de forma legible e indeleble indicando identificación, procedencia, fecha "
        "de muestreo, tipo de material y masa aproximada, previa coordinación con 24 horas de anticipación. El laboratorio "
        "comunicará por escrito el estado en que las recibe y cualquier no conformidad. Vencido el plazo de custodia, las "
        "muestras se eliminan conforme al procedimiento interno de disposición de residuos.",
        "7.3 Confidencialidad. La información del cliente y los resultados obtenidos son confidenciales y no se divulgan a "
        "terceros sin autorización escrita, salvo requerimiento de autoridad competente, en cuyo caso se informará al cliente.",
        "7.4 Informes. Se reproducen únicamente en su totalidad. El cliente no utilizará el nombre, la marca ni los informes "
        "del Laboratorio de Lara Consulting con fines publicitarios sin autorización escrita previa.",
        "7.5 Servicios tercerizados. Los ensayos identificados con el código EXT son ejecutados por un laboratorio externo "
        "bajo contrato. Esta condición se indicará igualmente en el informe de resultados, identificando el ensayo y el "
        "proveedor. El Laboratorio de Lara Consulting mantiene frente al cliente la responsabilidad por el servicio contratado.",
        "7.6 Modificaciones y cancelación. Toda variación del alcance obliga a emitir una nueva revisión de esta cotización, "
        "con ajuste de precio y plazo. En caso de cancelación posterior al inicio, el cliente reconocerá los ensayos "
        "concluidos o en proceso y la preparación de muestra ya realizada.",
        "7.7 Vigencia. Tras el vencimiento indicado en la cabecera, los precios quedan sujetos a revisión.",
    ]
    for condition in conditions:
        parts.extend([p(condition), Spacer(1, 4)])
    parts.append(
        KeepTogether(
            [
                p("8. Aceptación del cliente", "Section"),
                p("Firma: ___________________________________"),
                p("Nombre: _________________________________"),
                p("Fecha: ___________________________________"),
                Spacer(1, 8),
                p(h["approved_by"]),
                p("Por Lara Consulting & Engineering S.A.C."),
            ]
        )
    )

    def page(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(BRAND)
        canvas.drawRightString(A4[0] - 36, A4[1] - 31, f"{code} · Rev. {revision}")
        canvas.setFillColor(INK)
        canvas.drawString(36, 25, "Lara Consulting & Engineering S.A.C.")
        canvas.drawRightString(A4[0] - 36, 25, f"Página {doc.page}")

    doc.build(parts, onFirstPage=page, onLaterPages=page)
    return stream.getvalue()
