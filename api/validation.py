from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationError, field_validator, model_validator


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Login(Model):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Password(Model):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    password: str = Field(min_length=15, max_length=128)


class OwnPassword(Password):
    @field_validator("password")
    @classmethod
    def mixed(cls, value):
        if not (
            any(c.isupper() for c in value)
            and any(c.islower() for c in value)
            and any(c.isdigit() for c in value)
        ):
            raise ValueError("Incluye mayúsculas, minúsculas y números")
        return value


class Version(Model):
    version: int = Field(gt=0, strict=True)


class Sample(Model):
    id: UUID | None = None
    client_code: str = Field(min_length=1)
    row_key: UUID | None = None
    sampled_date: date | None = None
    sampled_time: time | None = None
    borehole: str = Field(default="", max_length=100)
    material: str = Field(min_length=1, max_length=100)
    depth_from: Decimal | None = Field(default=None, ge=0)
    depth_to: Decimal | None = Field(default=None, ge=0)
    quantity: int | None = Field(default=None, gt=0, strict=True)
    weight: Decimal | None = Field(default=None, gt=0, allow_inf_nan=False, decimal_places=1)
    easting: Decimal | None = Field(default=None, allow_inf_nan=False)
    northing: Decimal | None = Field(default=None, allow_inf_nan=False)
    notes: str = Field(default="", max_length=3000)
    description: str = Field(default="", max_length=3000)
    assay_ids: list[UUID] = Field(default_factory=list, max_length=40)

    @model_validator(mode="after")
    def valid_sample(self):
        if self.sampled_time and (not self.sampled_date or self.sampled_time.tzinfo):
            raise ValueError("La hora de Lima requiere fecha de muestreo.")
        if self.depth_from is not None and self.depth_to is not None and self.depth_to < self.depth_from:
            raise ValueError("Profundidades inválidas")
        if len(set(self.assay_ids)) != len(self.assay_ids):
            raise ValueError("Ensayos duplicados")
        return self


class CustodyFields(Model):
    """Editable copies, independent from the account and organization records."""

    applicant_company: str | None = Field(default=None, max_length=250)
    applicant_tax_id: str | None = Field(default=None, max_length=40)
    applicant_contacts: str | None = Field(default=None, max_length=400)
    applicant_position: str | None = Field(default=None, max_length=200)
    applicant_email: EmailStr | None = None
    applicant_phone: str | None = Field(default=None, max_length=120)
    custody_reference: str | None = Field(default=None, max_length=150)
    dispatch_date: date | None = None
    sender_name: str | None = Field(default=None, max_length=250)
    sender_phone: str | None = Field(default=None, max_length=120)
    sender_email: EmailStr | None = None
    shipping_method: str | None = Field(default=None, max_length=250)

    @field_validator("*", mode="before", check_fields=False)
    @classmethod
    def blank_custody_value(cls, value, info):
        if info.field_name in CustodyFields.model_fields and isinstance(value, str) and not value.strip():
            return None
        return value


# Applicant data is copied from the account by the server, so a gap there never blocks the client.
REQUIRED_CUSTODY = {
    "custody_reference": "N.º de solicitud o cadena de custodia del cliente",
    "dispatch_date": "Fecha de envío",
    "sender_name": "Personal responsable del envío",
    "sender_phone": "Teléfono del responsable",
}


class RequestCreate(CustodyFields):
    assay_columns: list[UUID] | None = Field(default=None, max_length=1000)
    draft_key: UUID | None = None
    project_id: str | None = Field(default=None, min_length=1, max_length=100)
    notes: str = Field(default="", max_length=5000)
    target_date: date | None = None
    estimated_arrival_date: date | None = None
    district: str = Field(min_length=1, max_length=100)
    province: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=100)
    samples: list[Sample] = Field(min_length=1, max_length=200)


class RequestEdit(RequestCreate, Version):
    pass


class MatrixRow(Model):
    """Raw cells of the sample matrix; a draft can still hold incomplete values."""

    borehole: str = Field(default="", max_length=100)
    client_code: str = ""
    depth_from: str = Field(default="", max_length=30)
    depth_to: str = Field(default="", max_length=30)
    material: str = Field(default="", max_length=100)
    sampled_date: str = Field(default="", max_length=20)
    sampled_time: str = Field(default="", max_length=20)
    quantity: str = Field(default="", max_length=30)
    weight: str = Field(default="", max_length=30)
    easting: str = Field(default="", max_length=30)
    northing: str = Field(default="", max_length=30)
    notes: str = Field(default="", max_length=3000)
    description: str = Field(default="", max_length=3000)
    assay_ids: list[UUID] = Field(default_factory=list, max_length=40)


class SampleMatrixExport(CustodyFields):
    draft: bool = True
    notes: str = Field(default="", max_length=5000)
    target_date: date | None = None
    estimated_arrival_date: date | None = None
    code: str = Field(default="", max_length=30)
    project: str = Field(default="", max_length=2000)
    district: str = Field(default="", max_length=100)
    province: str = Field(default="", max_length=100)
    department: str = Field(default="", max_length=100)
    assay_columns: list[UUID] = Field(default_factory=list, max_length=200)
    samples: list[MatrixRow] = Field(default_factory=list, max_length=200)


class DraftSample(Sample):
    client_code: str | None = None
    material: str | None = Field(default=None, max_length=100)

    @field_validator("client_code", "material", mode="before")
    @classmethod
    def missing_text(cls, value):
        return None if isinstance(value, str) and not value.strip() else value


class DraftCreate(RequestCreate):
    district: str | None = Field(default=None, min_length=1, max_length=100)
    province: str | None = Field(default=None, min_length=1, max_length=100)
    department: str | None = Field(default=None, min_length=1, max_length=100)
    samples: list[DraftSample] = Field(default_factory=list, max_length=200)

    @field_validator("project_id", "district", "province", "department", mode="before")
    @classmethod
    def missing_text(cls, value):
        return None if isinstance(value, str) and not value.strip() else value


class DraftEdit(DraftCreate, Version):
    pass


def complete_request(values):
    """Recheck required declarations before sending or editing a sent request."""
    from errors import AppError

    try:
        declaration = RequestCreate.model_validate(values)
    except ValidationError as error:
        labels = {
            "district": "Distrito",
            "province": "Provincia",
            "department": "Departamento",
            "samples": "al menos una muestra",
            "client_code": "Muestra",
            "material": "Tipo de muestra",
        }
        missing = []
        for issue in error.errors(include_input=False, include_context=False, include_url=False):
            location = issue["loc"]
            label = labels.get(location[-1] if location else None, "datos de la solicitud")
            if len(location) > 1 and location[0] == "samples" and isinstance(location[1], int):
                label = f"Muestra {location[1] + 1}: {label}"
            if label not in missing:
                missing.append(label)
        raise AppError(400, "Completa o revisa antes de enviar: " + "; ".join(missing) + ".") from None

    missing = [label for key, label in REQUIRED_CUSTODY.items() if not getattr(declaration, key)]
    if missing:
        raise AppError(400, "Completa los datos de la cadena antes de enviar: " + ", ".join(missing) + ".")
    return declaration


class SampleAssays(Model):
    sample_id: UUID
    assay_ids: list[UUID] = Field(max_length=40)

    @field_validator("assay_ids")
    @classmethod
    def unique_assays(cls, values):
        if len(values) != len(set(values)):
            raise ValueError("Ensayos duplicados")
        return values


class AssaysEdit(Version):
    samples: list[SampleAssays] = Field(min_length=1, max_length=200)


class AssayDecision(Model):
    task_id: UUID
    decision: Literal["APPROVED", "REJECTED"]
    reason: str = Field(default="", max_length=3000)

    @model_validator(mode="after")
    def rejection_reason(self):
        if self.decision == "REJECTED" and not self.reason:
            raise ValueError("Indica el motivo del rechazo")
        return self


class AssaysReview(Version):
    decisions: list[AssayDecision] = Field(min_length=1, max_length=200)


class AssaysResubmit(Version):
    task_ids: list[UUID] = Field(min_length=1, max_length=200)


def validate_coordinates(data, previous=None):
    # Historical values remain readable; validate only newly supplied/changed values.
    from errors import AppError

    for field, lower, upper, label in (
        ("easting", 100000, 1000000, "Coordenadas Este: debe tener seis dígitos enteros"),
        ("northing", 1000000, 10000000, "Coordenadas Norte: debe tener siete dígitos enteros"),
    ):
        value = getattr(data, field)
        if previous is not None and value == previous[field]:
            continue
        if value is not None and not lower <= value < upper:
            raise AppError(400, label + "; se permiten decimales.")


class QuoteDecision(Model):
    """The client decides on the exact revision that was shown, identified by its sha256."""

    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    decision: Literal["APPROVED", "REJECTED"]
    reason: str = Field(default="", max_length=3000)

    @model_validator(mode="after")
    def rejection_reason(self):
        if self.decision == "REJECTED" and not self.reason:
            raise ValueError("Indica el motivo del rechazo")
        return self


class Action(Version):
    action: Literal["submit", "approve", "observe", "reject", "close", "cancel"]
    reason: str = Field(default="", max_length=3000)


class ReceivedSample(Model):
    sample_id: UUID
    codigo_recepcion: str = Field(min_length=1, max_length=60)
    codigo_laboratorio: str = Field(min_length=1, max_length=60)
    condition: Literal["OK", "OBSERVED", "DAMAGED", "INSUFFICIENT"] = "OK"
    received_quantity: int | None = Field(default=None, gt=0, strict=True)
    received_weight: Decimal | None = Field(default=None, gt=0, allow_inf_nan=False, decimal_places=1)
    reception_notes: str = Field(default="", max_length=3000)

    @field_validator("codigo_recepcion", "codigo_laboratorio")
    @classmethod
    def normalize_code(cls, value):
        return value.upper()

    @model_validator(mode="after")
    def reason(self):
        if self.condition != "OK" and not self.reception_notes:
            raise ValueError("Describe la observación")
        return self


class Reception(Version):
    operation_id: UUID | None = None
    received_at: datetime
    transport: str = Field(default="", max_length=200)
    reason: str = Field(default="", max_length=3000)
    samples: list[ReceivedSample] = Field(min_length=1, max_length=200)

    @field_validator("received_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None:
            raise ValueError("Incluye zona horaria")
        return value


class TaskUpdate(Version):
    task_ids: list[UUID] = Field(min_length=1, max_length=200)
    action: Literal["assign", "start", "observe", "complete", "cancel", "resume"]
    technician_id: UUID | None = None
    planned_start: date | None = None
    planned_end: date | None = None
    reason: str = Field(default="", max_length=3000)

    @model_validator(mode="after")
    def dates(self):
        if self.planned_start and self.planned_end and self.planned_end < self.planned_start:
            raise ValueError("Fechas inválidas")
        return self


class Comment(Version):
    body: str = Field(min_length=1, max_length=5000)
    internal: bool = False


class TaskSelection(Version):
    request_id: UUID
    task_ids: list[UUID] = Field(min_length=1, max_length=200)


class WorkUpdate(Model):
    requests: list[TaskSelection] = Field(min_length=1, max_length=100)
    action: Literal["assign", "start", "observe", "complete", "cancel", "resume"]
    technician_id: UUID | None = None
    planned_start: date | None = None
    planned_end: date | None = None
    reason: str = Field(default="", max_length=3000)


class Organization(Model):
    name: str = Field(min_length=2, max_length=200)
    tax_id: str = Field(default="", max_length=30)
    active: bool = True
    is_internal: bool = False


class OrganizationEdit(Organization):
    active: bool
    is_internal: bool = False


class WorkOrder(Version):
    codigo_ot: str = Field(min_length=1, max_length=60)
    reason: str = Field(default="", max_length=3000)

    @field_validator("codigo_ot")
    @classmethod
    def normalize_code(cls, value):
        return value.upper()


UserRole = Literal["ADMIN", "MANAGER", "TECH", "CLIENT", "QUOTER"]


class UserCreate(Password):
    email: EmailStr
    organization_id: UUID | None = None
    name: str = Field(min_length=2, max_length=200)
    roles: list[UserRole] = Field(min_length=1, max_length=5)
    job_title: str | None = Field(default=None, max_length=150)
    phone: str | None = Field(default=None, max_length=30)


class UserEdit(Model):
    name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    organization_id: UUID | None = None
    roles: list[UserRole] = Field(min_length=1, max_length=5)
    job_title: str | None = Field(default=None, max_length=150)
    active: bool


class Catalog(Model):
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=3, max_length=200)
    method: str = Field(default="", max_length=200)
    category: str = Field(default="Geotecnia", max_length=100)
    price: Decimal = Field(gt=0, allow_inf_nan=False, decimal_places=2)
    active: bool = True
    min_days: Decimal | None = Field(default=None, ge=0.1, le=3650, decimal_places=2)
    max_days: Decimal | None = Field(default=None, ge=0.1, le=3650, decimal_places=2)
    reference_mass_kg: Decimal | None = Field(default=None, ge=0.01, le=100000, decimal_places=2)
    floor_price: Decimal | None = Field(default=None, ge=0.01, le=100000000, decimal_places=2)
    service_code: Literal["SER-001", "SER-002", "SER-003", "SER-004"] | None = None

    @model_validator(mode="after")
    def consistent_days(self):
        if self.min_days is not None and self.max_days is not None and self.min_days > self.max_days:
            raise ValueError("El plazo mínimo no puede superar el máximo.")
        return self
