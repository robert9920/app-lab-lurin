"""Build the private vector stationery from the approved Word PDF export.

Run offline with pypdfium2 and pypdf. Generation in Azure uses only the
checked-in sanitized PDF, pypdf and ReportLab.
"""

import argparse
import ctypes
from io import BytesIO
from pathlib import Path

import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject, RectangleObject
from pypdfium2 import raw

# Bands are in PDF points measured from the top of the exported A4 page.
# The two table bodies and the bank rows are generated separately.
BANDS = {
    "title": (0, 80, 122.18),
    "customer": (0, 122.18, 137.90),
    "contact": (0, 137.90, 153.74),
    "reference": (0, 153.74, 169.46),
    "dates": (0, 169.46, 192.86),
    "currency": (0, 192.86, 207.62),
    "assay_heading": (0, 207.62, 253.22),
    "service_heading": (0, 278.48, 324.53),
    "totals": (0, 339.08, 459.50),
    "samples": (0, 459.50, 612.00),
    "shipping": (1, 80, 208),
    "delivery": (1, 208, 344),
    "payment": (1, 344, 530.95),
    "exclusions_heading": (1, 559.70, 589),
    "exclusions_1": (1, 589, 613.6),
    "exclusions_2": (1, 613.6, 626.3),
    "exclusions_3": (1, 626.3, 639),
    "exclusions_4": (1, 639, 662.6),
    "exclusions_5": (1, 662.6, 686.1),
    "exclusions_6": (1, 686.1, 710),
    "exclusions_7": (1, 710, 722.5),
    "exclusions_8": (1, 722.5, 748),
    "terms": (2, 80, 320),
    "signature": (2, 320, 434),
}
REPLACED_LINES = {
    "dates": ((172, 192, 385),),
    "totals": ((398, 409, 300),),
    "delivery": ((235, 257, 55),),
    "payment": ((372, 394, 70), (396, 407, 70)),
    "exclusions_5": ((663, 685, 70),),
    "signature": ((399, 428, 300),),
}
FONTS = ("ArialMT", "Arial-BoldMT", "Arial-ItalicMT")
EXTENDABLE_BOTTOM_RULES = {"currency": 207.38, "signature": 431.47}


def object_text(obj, text_page):
    size = raw.FPDFTextObj_GetText(obj.raw, text_page.raw, None, 0)
    if not size:
        return ""
    buffer = (ctypes.c_ushort * ((size + 1) // 2))()
    raw.FPDFTextObj_GetText(obj.raw, text_page.raw, buffer, size)
    return bytes(buffer).decode("utf-16-le").rstrip("\0").strip()


def fragment(source, name, page_index=0):
    doc = pdfium.PdfDocument.new()
    doc.import_pages(source, [page_index])
    page = doc[0]
    height = page.get_height()
    text_page = page.get_textpage()
    pending = []
    for obj in page.get_objects(max_depth=1):
        x0, low, x1, high = obj.get_bounds()
        top, middle = height - high, height - (low + high) / 2
        watermark = obj.type == raw.FPDF_PAGEOBJ_IMAGE and top > 250 and x1 - x0 > 270
        if name == "frame":
            keep = middle < 70 or middle >= 792 or watermark
        else:
            _, start, end = BANDS[name]
            keep = start <= middle < end and not watermark
            if obj.type == raw.FPDF_PAGEOBJ_PATH:
                # A horizontal rule on a band boundary belongs to the
                # preceding band. The next band's fill begins just below it.
                keep = start + 0.005 < middle <= end + 0.005
                if name in EXTENDABLE_BOTTOM_RULES:
                    keep = keep and not (
                        high - low < 0.5
                        and abs(middle - EXTENDABLE_BOTTOM_RULES[name]) < 0.02
                    )
        if keep and obj.type == raw.FPDF_PAGEOBJ_TEXT:
            text = object_text(obj, text_page)
            keep = bool(text) and "{{" not in text
            if name == "frame" and middle > 793 and x0 > 400:
                keep = False
            if any(
                y0 <= top < y1 and x0 >= left
                for y0, y1, left in REPLACED_LINES.get(name, ())
            ):
                keep = False
        if not keep:
            pending.append(obj)
    text_page.close()
    for obj in pending:
        page.remove_obj(obj)
        obj.close()
    page.gen_content()
    content = BytesIO()
    doc.save(content)
    doc.close()
    return PdfReader(content).pages[0]


def font_resources(specimen, writer):
    entries = DictionaryObject()
    for page in specimen.pages:
        for ref in page["/Resources"]["/Font"].values():
            font = ref.get_object()
            name = str(font.get("/BaseFont")).split("+")[-1]
            if name in FONTS and NameObject("/" + name) not in entries:
                entries[NameObject("/" + name)] = font.clone(writer).indirect_reference
    if len(entries) != len(FONTS):
        raise ValueError(
            "El PDF de fuentes debe contener Arial normal, negrita y cursiva incrustadas."
        )
    return DictionaryObject({NameObject("/Font"): entries})


def prepare(source_path, specimen_path, output):
    source = pdfium.PdfDocument(source_path)
    if len(source) != 3 or any(
        abs(p.get_width() - 595.32) > 0.1 or abs(p.get_height() - 841.92) > 0.1
        for p in source
    ):
        raise ValueError(
            "La geometría de la plantilla cambió. Revisa las posiciones antes de publicar."
        )
    writer = PdfWriter()
    excluded = ("/Annots", "/Metadata", "/StructParents", "/PieceInfo")
    frame = writer.add_page(fragment(source, "frame"), excluded_keys=excluded)
    for name, (page_index, start, end) in BANDS.items():
        page = writer.add_page(
            fragment(source, name, page_index), excluded_keys=excluded
        )
        page[NameObject("/QuoteFragment")] = NameObject("/" + name)
        page.cropbox = RectangleObject(
            (
                0,
                float(page.mediabox.height) - end,
                float(page.mediabox.width),
                float(page.mediabox.height) - start,
            )
        )
        page[NameObject("/TrimBox")] = RectangleObject(page.cropbox)
    font_page = writer.add_blank_page(
        width=float(frame.mediabox.width), height=float(frame.mediabox.height)
    )
    font_page[NameObject("/Resources")] = font_resources(
        PdfReader(specimen_path), writer
    )
    source.close()
    writer.compress_identical_objects()
    buffer = BytesIO()
    writer.write(buffer)
    result = PdfReader(buffer)
    text = "\n".join(page.extract_text() for page in result.pages)
    if "{{" in text or "SCOTIABANK" in text or "Ahorro dólares" in text:
        raise ValueError(
            "Se detectó contenido variable o bancario en la base de cotización."
        )
    if not all(
        token in text
        for token in ("CONDICIONES GENERALES", "COTIZACIÓN", "Escanear", "P. unitario")
    ):
        raise ValueError("Faltan secciones de la plantilla aprobada.")
    output.write_bytes(buffer.getvalue())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="PDF original exportado desde Word")
    parser.add_argument(
        "specimen",
        type=Path,
        help="PDF Word de muestra con Arial normal, negrita y cursiva",
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    prepare(args.source, args.specimen, args.output)
