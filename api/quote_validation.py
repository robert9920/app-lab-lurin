from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from validation import Model, Version


class QuoteRules(Version):
    igv: Decimal = Field(ge=0, le=1, decimal_places=4)
    vigencia_dias: int = Field(ge=1, le=3650, strict=True)
    anticipo: Decimal = Field(ge=0, le=1, decimal_places=4)
    pago_dias: int = Field(ge=0, le=3650, strict=True)
    custodia_dias: int = Field(ge=0, le=3650, strict=True)
    descuento_maximo: Decimal = Field(ge=0, le=1, decimal_places=4)
    dias_muestra_adicional: Decimal = Field(ge=0, le=90, decimal_places=2)
    margen_externo: Decimal = Field(ge=0, le=10, decimal_places=4)
    muestras_preparacion: int = Field(ge=1, le=1000, strict=True)
    muestras_eliminacion: int = Field(ge=1, le=1000, strict=True)
    prefijo: str = Field(pattern=r"^[A-Z0-9][A-Z0-9-]{0,22}-$")
    ultimo_correlativo: int = Field(ge=0, le=999999999, strict=True)
    version_tarifario: str = Field(min_length=1, max_length=60)


class QuoteBank(Model):
    bank: str = Field(min_length=1, max_length=100)
    account_type: str = Field(min_length=1, max_length=100)
    account: str = Field(min_length=1, max_length=60, pattern=r"^[0-9 -]+$")
    cci: str = Field(min_length=1, max_length=60, pattern=r"^[0-9 -]+$")


class QuoteHeader(Model):
    customer: str = Field(default="", max_length=200)
    tax_id: str = Field(default="", max_length=30)
    contact: str = Field(default="", max_length=200)
    job_title: str = Field(default="", max_length=150)
    email: str = Field(default="", max_length=254)
    reference: str = Field(default="", max_length=250)
    customer_request: str = Field(default="Directo", max_length=150)
    prepared_by: str = Field(default="", max_length=200)
    approved_by: str = Field(default="Michel BARBE / Gerente del Laboratorio", max_length=200)
    issue_date: date
    valid_until: date | None = None

    @model_validator(mode="after")
    def valid_offer_dates(self):
        if self.valid_until and self.valid_until < self.issue_date:
            raise ValueError("La vigencia debe ser igual o posterior a la emisión.")
        return self

    sample_count: int | None = Field(default=None, ge=1, le=1000, strict=True)
    mass_per_sample: Decimal | None = Field(default=None, ge=0.1, le=100000, decimal_places=1)
    declared_days: int | None = Field(default=None, ge=1, le=100000, strict=True)

    @field_validator("issue_date")
    @classmethod
    def date_range(cls, value):
        if not 2000 <= value.year <= 2100:
            raise ValueError("Fecha de emisión fuera de rango.")
        return value


class QuoteLine(Model):
    source: Literal["APPROVED", "CATALOG", "EXT"]
    catalog_id: UUID | None = None
    task_ids: list[UUID] = Field(default_factory=list, max_length=1000)
    quantity: int | None = Field(default=None, ge=0, le=100000, strict=True)
    discount: Decimal = Field(default=Decimal(0), ge=0, le=1, decimal_places=4)
    description: str = Field(default="", max_length=600)
    method: str = Field(default="", max_length=200)
    supplier_cost: Decimal | None = Field(default=None, ge=0, le=100000000, decimal_places=2)
    max_days: Decimal | None = Field(default=None, ge=0, le=3650, decimal_places=2)

    @model_validator(mode="after")
    def valid_source(self):
        external_fields = (
            self.description or self.method or self.supplier_cost is not None or self.max_days is not None
        )
        valid = {
            "APPROVED": self.catalog_id and self.task_ids and self.quantity is None and not external_fields,
            "CATALOG": self.catalog_id
            and not self.task_ids
            and (self.quantity or 0) >= 1
            and not external_fields,
            # Every field of a third-party line is optional; an empty quantity counts as zero.
            "EXT": not self.catalog_id and not self.task_ids,
        }
        if not valid[self.source] or len(set(self.task_ids)) != len(self.task_ids):
            raise ValueError("Revisa los campos de la partida y sus ensayos seleccionados.")
        return self


class QuoteInput(Model):
    request_id: UUID | None = None
    quote_id: UUID | None = None
    previous_revision: int = Field(default=0, ge=0, strict=True)
    # sha256 of the latest revision being edited in place; its number is previous_revision.
    replace_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    header: QuoteHeader
    lines: list[QuoteLine] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def valid_replacement(self):
        if self.replace_sha256 and (self.quote_id is None or self.previous_revision < 1):
            raise ValueError("Indica la cotización y la revisión que se edita.")
        return self


class QuoteIssue(QuoteInput):
    calculation_token: str = Field(pattern=r"^[a-f0-9]{64}$")
    idempotency_key: UUID
    exception_confirmed: bool = False
    exception_reason: str = Field(default="", max_length=2000)
