from io import StringIO
import json

import pandas as pd

from app.schemas.document import ExtractedDocument


class ExportService:
    def to_json_bytes(self, document: ExtractedDocument) -> bytes:
        return document.model_dump_json(indent=2).encode("utf-8")

    def to_csv_bytes(self, document: ExtractedDocument) -> bytes:
        rows: list[dict[str, object]] = []
        shared = {
            "document_type": document.document_type,
            "invoice_number": document.invoice_number,
            "purchase_order_number": document.purchase_order_number,
            "supplier": document.supplier,
            "customer": document.customer,
            "document_date": document.document_date.isoformat() if document.document_date else None,
            "currency": document.currency,
            "total_amount": document.total_amount,
        }

        if document.items:
            for item in document.items:
                rows.append(
                    {
                        **shared,
                        "item_name": item.name,
                        "item_quantity": item.quantity,
                        "item_unit": item.unit,
                        "item_unit_price": item.unit_price,
                        "item_amount": item.amount,
                    }
                )
        else:
            rows.append(shared)

        frame = pd.DataFrame(rows)
        buffer = StringIO()
        frame.to_csv(buffer, index=False)
        return buffer.getvalue().encode("utf-8")

    def filename_for(self, original_filename: str, export_format: str) -> str:
        stem = original_filename.rsplit(".", 1)[0]
        extension = "json" if export_format == "json" else "csv"
        return f"{stem}_extracted.{extension}"
