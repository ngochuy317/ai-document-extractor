from datetime import date

from app.core.config import Settings
from app.services.extraction_service import ExtractionService
from app.services.llm_service import LLMExtractionService
from app.services.text_parser import TextParser


def test_text_parser_extracts_txt() -> None:
    parser = TextParser()
    text = parser.extract_text("sample.txt", b"hello world")
    assert text == "hello world"


def test_mock_llm_extracts_invoice_fields() -> None:
    service = LLMExtractionService(Settings(llm_mode="mock"))
    result = service.extract_structured_document(
        "\n".join(
            [
                "ABC Supplier Ltd.",
                "Invoice Number: INV-001",
                "Customer: BigC",
                "Document Date: 2026-05-26",
                "Currency: USD",
                "Rice | 100 | kg | 2.5 | 250",
                "Total Amount: 250",
            ]
        )
    )
    assert result.document_type == "invoice"
    assert result.extraction_mode == "mock"
    assert result.invoice_number == "INV-001"
    assert result.customer == "BigC"
    assert result.document_date == date(2026, 5, 26)
    assert result.total_amount == 250
    assert len(result.items) == 1


def test_extraction_service_connects_parser_and_llm() -> None:
    extraction_service = ExtractionService(
        text_parser=TextParser(),
        llm_service=LLMExtractionService(Settings(llm_mode="mock")),
    )
    result = extraction_service.extract_document("invoice.txt", b"Invoice Number: INV-009")
    assert result.extraction_mode == "mock"
    assert result.invoice_number == "INV-009"
