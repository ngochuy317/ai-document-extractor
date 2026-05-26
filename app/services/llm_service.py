from __future__ import annotations

from datetime import date, datetime
import json
import logging
import re
from typing import Any

from app.core.config import Settings
from app.schemas.document import ExtractedDocument, LineItem


SYSTEM_PROMPT = """You extract structured business data from import/export documents.
Return valid JSON only.
Use these keys exactly:
- document_type
- invoice_number
- purchase_order_number
- supplier
- customer
- document_date
- currency
- items
- total_amount

Rules:
- document_type must be one of: invoice, packing_list, purchase_order, unknown
- document_date must be ISO format YYYY-MM-DD when found, otherwise null
- items must be an array of objects with keys: name, quantity, unit, unit_price, amount
- unknown or missing fields must be null
- keep numbers as numbers, not strings
"""


logger = logging.getLogger(__name__)


class LLMExtractionService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client: Any | None = None
        if settings.openai_api_key and settings.llm_mode != "mock":
            try:
                from openai import OpenAI
            except ImportError as exc:
                raise RuntimeError(
                    "openai package is required when OPENAI_API_KEY is configured."
                ) from exc
            self.client = OpenAI(api_key=settings.openai_api_key)

    def extract_structured_document(self, raw_text: str) -> ExtractedDocument:
        trimmed_text = raw_text[: self.settings.max_input_chars]
        if self.settings.use_mock_llm or self.client is None:
            logger.info("Using mock extraction mode for document processing.")
            return self._mock_extract(trimmed_text)

        try:
            response = self.client.chat.completions.create(
                model=self.settings.openai_model,
                temperature=0,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": (
                            "Extract structured data from the following document text.\n"
                            "Return JSON only.\n\n"
                            f"{trimmed_text}"
                        ),
                    },
                ],
            )
            content = response.choices[0].message.content or "{}"
            document = ExtractedDocument.model_validate(json.loads(content))
            document.extraction_mode = "openai"
            logger.info("Using OpenAI extraction mode for document processing.")
            return document
        except Exception:
            logger.exception("OpenAI extraction failed. Falling back to mock extraction.")
            return self._mock_extract(trimmed_text)

    def _mock_extract(self, raw_text: str) -> ExtractedDocument:
        document_type = self._detect_document_type(raw_text)
        items = self._extract_items(raw_text)
        total_amount = self._extract_amount(raw_text, [r"total amount", r"grand total", r"total"])
        if total_amount is None and items:
            calculated_total = sum(item.amount or 0 for item in items)
            total_amount = calculated_total or None

        return ExtractedDocument(
            document_type=document_type,
            extraction_mode="mock",
            invoice_number=self._extract_token(raw_text, [r"invoice\s*(?:number|no\.?|#)"]),
            purchase_order_number=self._extract_token(raw_text, [r"purchase\s*order\s*(?:number|no\.?|#)", r"po\s*(?:number|no\.?|#)"]),
            supplier=self._extract_label_value(raw_text, ["supplier", "seller", "exporter"]) or self._fallback_company(raw_text),
            customer=self._extract_label_value(raw_text, ["customer", "buyer", "bill to", "consignee"]),
            document_date=self._extract_date(raw_text),
            currency=self._extract_currency(raw_text),
            items=items,
            total_amount=total_amount,
        )

    def _detect_document_type(self, raw_text: str) -> str:
        lowered = raw_text.lower()
        if "invoice" in lowered:
            return "invoice"
        if "packing list" in lowered:
            return "packing_list"
        if "purchase order" in lowered or re.search(r"\bpo\b", lowered):
            return "purchase_order"
        return "unknown"

    def _extract_token(self, raw_text: str, labels: list[str]) -> str | None:
        for label in labels:
            pattern = rf"{label}\s*[:#-]?\s*([A-Z0-9-\/]+)"
            match = re.search(pattern, raw_text, flags=re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    def _extract_label_value(self, raw_text: str, labels: list[str]) -> str | None:
        for label in labels:
            pattern = rf"{label}\s*:\s*(.+)"
            match = re.search(pattern, raw_text, flags=re.IGNORECASE)
            if match:
                return match.group(1).strip().splitlines()[0][:120]
        return None

    def _fallback_company(self, raw_text: str) -> str | None:
        for line in raw_text.splitlines():
            cleaned = line.strip()
            if cleaned and len(cleaned) > 4:
                return cleaned[:120]
        return None

    def _extract_date(self, raw_text: str) -> date | None:
        patterns = [
            r"(\d{4}-\d{2}-\d{2})",
            r"(\d{2}/\d{2}/\d{4})",
            r"(\d{2}-\d{2}-\d{4})",
        ]
        for pattern in patterns:
            match = re.search(pattern, raw_text)
            if not match:
                continue
            value = match.group(1)
            for date_format in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
                try:
                    return datetime.strptime(value, date_format).date()
                except ValueError:
                    continue
        return None

    def _extract_currency(self, raw_text: str) -> str | None:
        match = re.search(r"\b(USD|EUR|VND|JPY|CNY|SGD)\b", raw_text, flags=re.IGNORECASE)
        if match:
            return match.group(1).upper()
        if "$" in raw_text:
            return "USD"
        return None

    def _extract_amount(self, raw_text: str, labels: list[str]) -> float | None:
        number_pattern = r"([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)"
        for label in labels:
            pattern = rf"{label}\s*[:=]?\s*{number_pattern}"
            match = re.search(pattern, raw_text, flags=re.IGNORECASE)
            if match:
                return float(match.group(1).replace(",", ""))
        return None

    def _extract_items(self, raw_text: str) -> list[LineItem]:
        items: list[LineItem] = []
        for line in raw_text.splitlines():
            columns = [part.strip() for part in line.split("|")]
            if len(columns) < 5 or columns[0].lower() in {"item", "description"}:
                continue
            quantity = self._safe_float(columns[1])
            unit_price = self._safe_float(columns[3])
            amount = self._safe_float(columns[4])
            items.append(
                LineItem(
                    name=columns[0],
                    quantity=quantity,
                    unit=columns[2] or None,
                    unit_price=unit_price,
                    amount=amount,
                )
            )
        return items

    def _safe_float(self, value: str) -> float | None:
        cleaned = value.replace(",", "").strip()
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
