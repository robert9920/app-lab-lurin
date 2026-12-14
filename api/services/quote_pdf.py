"""Compose an issued PDF from vector fragments exported by Word."""

import unicodedata
from datetime import date
from decimal import Decimal
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from errors import AppError

TEMPLATE = Path(__file__).resolve().parents[1] / "data" / "quote-template.pdf"
ARIAL = "QuoteArial"
BOLD = "QuoteArialBold"
ITALIC = "QuoteArialItalic"
RED = colors.HexColor("#c00000")
GRAY = colors.HexColor("#595959")
GRID = colors.HexColor("#d9d9d9")
OUTLINE = colors.HexColor("#bfbfbf")
LIGHT_GRAY = colors.HexColor("#f2f2f2")
MAP = "https://www.google.com/maps?q=-12.270035,-76.821993"
MARGIN = 56.64
RIGHT = 538.69
TOP = 80
BOTTOM = 781
LEADING = 10.8

ASSAY_COLUMNS = (56.76, 82.94, 126.98, 355.87, 386.95, 456.91, 538.89)
SERVICE_COLUMNS = (56.76, 82.94, 126.98, 315.88, 355.87, 386.95, 456.91, 538.89)
BANK_COLUMNS = (56.76, 161.96, 281.99, 408.91, 538.89)
CUSTOMER_COLUMNS = (56.88, 144.38, 297.89, 385.39, 538.90)
SIGNATURE_COLUMNS = (56.88, 297.89, 538.90)


def pct(fraction):
    return format((Decimal(fraction) * 100).normalize(), "f")


def usd(value):
    return f"{Decimal(value):,.2f}"


def format_date(value):
    value = value if isinstance(value, date) else date.fromisoformat(value)
    return value.strftime("%d/%m/%Y")


@lru_cache(maxsize=1)
def template_bytes():
    try:
        return TEMPLATE.read_bytes()
    except OSError:
        raise AppError(503, "La plantilla PDF de cotización no está disponible.") from None


@lru_cache(maxsize=1)
def install_fonts():
    page = PdfReader(BytesIO(template_bytes())).pages[-1]
    fonts = page["/Resources"]["/Font"]
    for key, registered in (("/ArialMT", ARIAL), ("/Arial-BoldMT", BOLD), ("/Arial-ItalicMT", ITALIC)):
        font = fonts[key]
        if "/DescendantFonts" in font:
            font = font["/DescendantFonts"][0].get_object()
        program = font["/FontDescriptor"]["/FontFile2"].get_data()
        pdfmetrics.registerFont(TTFont(registered, BytesIO(program)))


def clean_text(value):
    return " ".join(unicodedata.normalize("NFC", str(value or "")).split())


def wrap(text, width, font, size):
    """Fit a cell both for ordinary words and for long unbroken references."""
    lines = []
    line = ""
    for word in clean_text(text).split():
        candidate = f"{line} {word}" if line else word
        if pdfmetrics.stringWidth(candidate, font, size) <= width:
            line = candidate
            continue
        if line:
            lines.append(line)
            line = ""
        for character in word:
            if line and pdfmetrics.stringWidth(line + character, font, size) > width:
                lines.append(line)
                line = ""
            line += character
    return [*lines, line] if line or not lines else lines


class Layout:
    def __init__(self, template):
        self.template = template
        self.width = float(template.pages[0].mediabox.width)
        self.height = float(template.pages[0].mediabox.height)
        self.blocks = {
            str(p["/QuoteFragment"]).lstrip("/"): p for p in template.pages if "/QuoteFragment" in p
        }
        self.stream = BytesIO()
        self.draw = Canvas(self.stream, pagesize=(self.width, self.height), pdfVersion=(1, 7))
        self.pages = [[]]
        self.y = TOP

    def new_page(self):
        self.draw.showPage()
        self.pages.append([])
        self.y = TOP

    def space(self, height):
        if self.y + height > BOTTOM:
            self.new_page()
            return True
        return False

    def top(self, key):
        return self.height - float(self.blocks[key].cropbox.top)

    def block_height(self, key):
        return float(self.blocks[key].cropbox.height)

    def place(self, key):
        """Keep the original Word vector objects in their measured coordinates."""
        height = self.block_height(key)
        self.space(height)
        origin = self.y
        shift = origin - self.top(key)
        self.pages[-1].append((self.blocks[key], -shift))
        self.y += height
        return shift

    def text(self, text, x, baseline, *, size=8.04, font=ARIAL, color=colors.black, align="left"):
        self.draw.setFont(font, size)
        self.draw.setFillColor(color)
        draw = {
            "left": self.draw.drawString,
            "right": self.draw.drawRightString,
            "center": self.draw.drawCentredString,
        }[align]
        draw(x, self.height - baseline, str(text))

    def rows(self, texts, x, baseline, *, size=8.04, font=ARIAL, color=colors.black, align="left"):
        for index, line in enumerate(texts):
            self.text(line, x, baseline + index * LEADING, size=size, font=font, color=color, align=align)

    def grid(self, columns, top, height, shaded=(), border=GRID):
        """Use the red table headers from Word and continue their ruled body."""
        for idx, (left, right) in enumerate(zip(columns, columns[1:])):
            if idx in shaded:
                self.draw.setFillColor(LIGHT_GRAY)
                self.draw.rect(left, self.height - top - height, right - left, height, fill=1, stroke=0)
        self.draw.setStrokeColor(border)
        self.draw.setLineWidth(0.48)
        bottom = self.height - top - height
        self.draw.line(columns[0], bottom, columns[-1], bottom)
        for x in columns:
            self.draw.line(x, self.height - top, x, bottom)

    def customer(self, key, left, right, baseline):
        font, size = (ARIAL, 8.04) if key == "currency" else (BOLD, 9)
        a = wrap(left, 144, font, size)
        b = wrap(right, 144, font, size)
        extra = LEADING * (max(len(a), len(b)) - 1)
        self.space(self.block_height(key) + extra)
        shift = self.place(key)
        if key == "currency":
            # This row ends the Word table, so it owns its moving bottom rule.
            self.grid(CUSTOMER_COLUMNS, self.y - 0.48, extra + 0.24, (0, 2), OUTLINE)
        elif extra:
            self.grid(CUSTOMER_COLUMNS, self.y - 0.25, extra + 0.25, (0, 2))
        self.y += extra
        self.rows(a, 148.58, baseline + shift, font=font, size=size)
        self.rows(b, 389.59, baseline + shift, font=font, size=size)

    def rich_line(self, lead, content, x, baseline, shift, width=None):
        """Preserve the Word line's bold lead and use the same font on the following text."""
        self.text(lead, x, baseline + shift, font=BOLD, size=9)
        x_after = x + pdfmetrics.stringWidth(lead, BOLD, 9)
        right = width or RIGHT
        # The numerical substitutions are shorter than the markers. Wrap with
        # a hanging start if the original paragraph occupies two lines.
        first, *remaining = wrap(content, right - x_after, ARIAL, 9)
        self.text(first, x_after, baseline + shift, size=9)
        if remaining:
            self.rows(wrap(" ".join(remaining), right - x, ARIAL, 9), x, baseline + LEADING + shift, size=9)

    def quote_lines(self, section, entries, service=False):
        columns = SERVICE_COLUMNS if service else ASSAY_COLUMNS
        minimum = 14.55 if service else 25.26
        prepared = []
        for item, row in entries:
            w = columns[3] - columns[2] - 8
            main = wrap(row["description"], w, BOLD, 8.04)
            detail = []
            if not service and row.get("method"):
                detail.extend(wrap(row["method"], w, ITALIC, 7.56))
            if not service and row["code"] == "EXT":
                detail.extend(wrap("Servicio tercerizado – ver punto 7.5", w, ITALIC, 7.56))
            code = wrap(row["code"], columns[2] - columns[1] - 8, ARIAL, 8.04)
            lines = max(len(main) + len(detail), len(code))
            height = max(minimum, 3.75 + LEADING * lines)
            prepared.append((item, row, main, detail, code, height))
        self.space(self.block_height(section) + (prepared[0][-1] if prepared else minimum))
        self.place(section)
        if not prepared:
            self.grid(columns, self.y, minimum)
            self.y += minimum
        for item, row, main, detail, code, height in prepared:
            if self.space(height):
                self.place(section)
            y = self.y
            self.grid(columns, y, height)
            center = y + height / 2 + 2.75
            baseline = y + min(10.4, height - 3)
            self.text(item, (columns[0] + columns[1]) / 2, center, align="center")
            self.rows(code, columns[1] + 4.3, baseline)
            self.rows(main, columns[2] + 4.2, baseline, font=BOLD)
            self.rows(
                detail, columns[2] + 4.2, baseline + len(main) * LEADING, font=ITALIC, color=GRAY, size=7.56
            )
            if service:
                self.text(row["unit"], (columns[3] + columns[4]) / 2, center, align="center")
            quantity = "" if row["quantity"] is None else row["quantity"]
            self.text(quantity, (columns[-4] + columns[-3]) / 2, center, align="center")
            self.text(usd(row["unit_price"]), columns[-2] - 4.2, center, align="right")
            self.text(usd(row["amount"]), columns[-1] - 4.2, center, align="right")
            self.y += height

    def bank_rows(self, accounts):
        for account in accounts:
            cells = [
                wrap(account[key], x1 - x0 - 8.4, BOLD if i == 0 else ARIAL, 8.04)
                for i, (key, x0, x1) in enumerate(
                    zip(("bank", "account_type", "account", "cci"), BANK_COLUMNS, BANK_COLUMNS[1:])
                )
            ]
            height = 14.375 + (max(map(len, cells)) - 1) * LEADING
            self.space(height)
            self.grid(BANK_COLUMNS, self.y, height)
            for i, (lines, left) in enumerate(zip(cells, BANK_COLUMNS)):
                self.rows(lines, left + 4.3, self.y + 9.8, font=BOLD if i == 0 else ARIAL)
            self.y += height

    def finish(self, code, revision):
        overlay = PdfReader(BytesIO(self.draw.getpdfdata()))
        writer = PdfWriter()
        total = len(self.pages)
        for number, (content, overlay_page) in enumerate(zip(self.pages, overlay.pages), 1):
            target = writer.add_blank_page(width=self.width, height=self.height)
            target.merge_page(self.template.pages[0])
            for block, offset in content:
                target.merge_translated_page(block, 0, offset)
            target.merge_page(overlay_page)
            frame = BytesIO()
            label = Canvas(frame, pagesize=(self.width, self.height))
            label.setFont(BOLD, 7.56)
            label.setFillColor(RED)
            label.drawRightString(RIGHT, self.height - 50.0, f"{code} · Rev. {revision}")
            label.setFillColor(GRAY)
            label.setFont(ARIAL, 6.48)
            label.drawRightString(RIGHT, self.height - 811.4, f"Página {number} de {total}")
            label.save()
            target.merge_page(PdfReader(frame).pages[0])
        writer.add_metadata({"/Title": f"Cotización {code} · R{revision}", "/Author": "Lara Consulting"})
        writer.compress_identical_objects()
        result = BytesIO()
        writer.write(result)
        return result.getvalue()


def render(view, rules, bank_accounts):
    install_fonts()
    layout = Layout(PdfReader(BytesIO(template_bytes())))
    code = view["quote_code"]
    h = view["header"]

    shift = layout.place("title")
    layout.text(code, RIGHT, 97 + shift, size=12, font=BOLD, color=colors.HexColor("#262626"), align="right")
    layout.customer("customer", h["customer"], h["tax_id"], 133.6)
    contact = " / ".join(v for v in (h["job_title"], h["email"]) if v)
    layout.customer("contact", h["contact"], contact, 149.3)
    layout.customer("reference", h["reference"], h["customer_request"], 165.1)
    shift = layout.place("dates")
    layout.text(format_date(h["issue_date"]), 148.58, 184.1 + shift)
    validity_days = (
        date.fromisoformat(str(view["valid_until"])) - date.fromisoformat(str(h["issue_date"]))
    ).days
    layout.text(f"{validity_days} días calendario · hasta", 389.59, 179.8 + shift)
    layout.text(format_date(view["valid_until"]), 389.59, 189 + shift)
    layout.customer("currency", "", h["approved_by"], 203)

    entries = list(enumerate(view["lines"], 1))
    layout.quote_lines("assay_heading", [(i, r) for i, r in entries if r["kind"] == "ASSAY"])
    layout.quote_lines(
        "service_heading", [(i, r) for i, r in entries if r["kind"] == "SERVICE"], service=True
    )
    shift = layout.place("totals")
    for key, y, size in (
        ("subtotal_assays", 360.9, 8.04),
        ("subtotal_services", 375.5, 8.04),
        ("subtotal", 390.9, 9),
        ("tax", 405.9, 8.04),
        ("total", 421.2, 9),
    ):
        layout.text(usd(view[key]), 534.69, y + shift, size=size, font=BOLD, align="right")
    layout.text(f"IGV ({pct(rules['igv'])} %)", 422.1, 406 + shift, font=BOLD, align="right")
    shift = layout.place("samples")
    for x, value in (
        (137.2, h["sample_count"]),
        (297.7, f"{h['mass_per_sample']:.1f}"),
        (458.55, f"{view['total_mass']:.1f}"),
    ):
        layout.text(value, x, 548.2 + shift, size=9, font=BOLD, align="center")

    # Keep the Word template's section starts. Longer tables get extra pages
    # before the following section, using the same stationery.
    layout.new_page()
    shift = layout.place("shipping")
    layout.draw.linkURL(MAP, (251.78, 689.79 - shift, 338.96, 699.57 - shift), relative=0)
    shift = layout.place("delivery")
    layout.rich_line(
        f"Plazo estimado: {h['declared_days']} días hábiles, ",
        "computados desde el día hábil siguiente al cumplimiento de las condiciones de inicio. "
        "Días hábiles son de lunes a viernes, excluyendo feriados. El plazo incluye la revisión y emisión del informe.",
        MARGIN,
        243.2,
        shift,
    )
    shift = layout.place("payment")
    layout.rich_line(
        "Modalidad: ",
        f"{pct(rules['anticipo'])} % de anticipo contra aceptación de la cotización o emisión de la orden de servicio, "
        "y el saldo contra entrega del informe de resultados.",
        71.66,
        380.2,
        shift,
    )
    layout.rich_line(
        "Plazo de pago del saldo: ",
        f"{rules['pago_dias']} días calendario desde la recepción de la factura electrónica.",
        71.66,
        403.8,
        shift,
    )
    layout.bank_rows(bank_accounts)

    layout.space(layout.block_height("exclusions_heading") + layout.block_height("exclusions_1"))
    layout.place("exclusions_heading")
    for num in range(1, 9):
        shift = layout.place(f"exclusions_{num}")
        if num == 5:
            message = (
                f"Almacenamiento de muestras más allá de {rules['custodia_dias']} días calendario desde la emisión "
                "del informe, así como su devolución al cliente."
            )
            layout.rows(wrap(message, RIGHT - 71.66, ARIAL, 9), 71.66, 671.2 + shift, size=9)

    layout.new_page()
    layout.place("terms")
    lines = wrap(h["approved_by"], 225, BOLD, 8.04)
    extra = LEADING * (len(lines) - 1)
    layout.space(layout.block_height("signature") + extra)
    shift = layout.place("signature")
    layout.grid(SIGNATURE_COLUMNS, 431.23 + shift, extra + 0.24, border=OUTLINE)
    layout.rows(lines, 302.21, 407.8 + shift, font=BOLD)
    layout.text(
        "Por Lara Consulting & Engineering S.A.C.",
        302.21,
        418.7 + shift + extra,
        size=7.56,
        color=GRAY,
    )
    return layout.finish(code, view["revision"])
