"""Export of the request form sample matrix to PDF and Excel, on fictitious PostgreSQL."""

import zipfile
from io import BytesIO
from uuid import uuid4

from pypdf import PdfReader

from database import execute, one
from services.documents import validate_pdf
from test_workflow import identity, invoke


def matrix(db):
    assay = one(db, "SELECT id,nombre,metodo FROM catalogo_ensayos WHERE metodo<>'' ORDER BY codigo LIMIT 1")
    other = one(db, "SELECT id FROM catalogo_ensayos WHERE id<>:id ORDER BY codigo LIMIT 1", id=assay["id"])
    execute(db, "UPDATE catalogo_ensayos SET metodo='ASTM D2216' WHERE id=:id", id=assay["id"])
    execute(
        db, "UPDATE catalogo_ensayos SET metodo='Por confirmar con laboratorio' WHERE id=:id", id=other["id"]
    )
    assay = {**assay, "method": "ASTM D2216"}
    data = {
        "project": "Cliente externo",
        "district": "Lurín",
        "province": "Lima",
        "department": "Lima",
        "assay_columns": [str(assay["id"]), str(other["id"])],
        "samples": [
            {
                "borehole": "DH-01",
                "client_code": "M-01 <&>",
                "depth_from": "1.5",
                "depth_to": "2",
                "material": "Suelo",
                "sampled_date": "2026-12-01",
                "sampled_time": "08:30",
                "quantity": "2",
                "weight": "1.2",
                "easting": "123456.7",
                "northing": "8654321",
                "notes": "=SUM(A1:A2)",
                "assay_ids": [str(assay["id"])],
            },
            {"client_code": "", "material": "", "assay_ids": []},
        ],
    }
    return assay, data


def export(db, user, kind, data):
    return invoke("export_sample_matrix", "POST", data, route={"format": kind}, headers=identity(db, user))


def test_pdf_export_contains_matrix_and_methods(db, users):
    assay, data = matrix(db)
    result = export(db, users["cliente"], "pdf", data)
    assert result.status_code == 200
    assert result.mimetype == "application/pdf"
    content = result.get_body()
    validate_pdf(content)
    text = " ".join(" ".join(page.extract_text().split()) for page in PdfReader(BytesIO(content)).pages)
    for phrase in ("MUESTRAS Y ENSAYOS", "M-01 <&>", "01/12/2026", "123456.7", "Coordenadas", "Total: 1"):
        assert phrase in text
    assert assay["method"] in text
    assert "Por confirmar" not in text


def test_xlsx_export_is_valid_and_escapes_text(db, users):
    assay, data = matrix(db)
    result = export(db, users["cliente"], "xlsx", data)
    assert result.status_code == 200
    assert "spreadsheetml" in result.mimetype
    with zipfile.ZipFile(BytesIO(result.get_body())) as archive:
        assert {"[Content_Types].xml", "xl/workbook.xml", "xl/worksheets/sheet1.xml", "xl/styles.xml"} <= set(
            archive.namelist()
        )
        sheet = archive.read("xl/worksheets/sheet1.xml").decode()
    assert "M-01 &lt;&amp;&gt;" in sheet
    assert "<f>" not in sheet and "=SUM(A1:A2)" in sheet
    assert "<v>123456.7</v>" in sheet
    assert assay["name"].split()[0] in sheet
    assert "ASTM D2216" in sheet and "Por confirmar" not in sheet


def test_export_permissions_and_validation(db, users):
    _, data = matrix(db)
    for account in ("jefe", "tecnico", "admin"):
        assert export(db, users[account], "pdf", data).status_code == 403
    assert export(db, users["cliente"], "docx", data).status_code == 404
    assert export(db, users["cliente"], "pdf", {**data, "extra": 1}).status_code == 400
    missing = {**data, "assay_columns": [str(uuid4())]}
    assert export(db, users["cliente"], "xlsx", missing).status_code == 404
    assert invoke("export_sample_matrix", "POST", data, route={"format": "pdf"}).status_code == 401
