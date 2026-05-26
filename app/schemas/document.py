from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


DocumentType = Literal["invoice", "packing_list", "purchase_order", "unknown"]
ExtractionMode = Literal["openai", "mock"]


class LineItem(BaseModel):
    name: str
    quantity: float | None = None
    unit: str | None = None
    unit_price: float | None = None
    amount: float | None = None


class ExtractedDocument(BaseModel):
    document_type: DocumentType = "unknown"
    extraction_mode: ExtractionMode = "mock"
    invoice_number: str | None = None
    purchase_order_number: str | None = None
    supplier: str | None = None
    customer: str | None = None
    document_date: date | None = None
    currency: str | None = None
    items: list[LineItem] = Field(default_factory=list)
    total_amount: float | None = None

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        if value is None:
            return value
        cleaned = value.strip().upper()
        return cleaned[:3] if cleaned else None


class UploadResponse(BaseModel):
    filename: str
    content_type: str
    raw_text: str
