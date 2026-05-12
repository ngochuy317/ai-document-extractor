from app.schemas.document import ExtractedDocument
from app.services.llm_service import LLMExtractionService
from app.services.text_parser import TextParser


class ExtractionService:
    def __init__(self, text_parser: TextParser, llm_service: LLMExtractionService) -> None:
        self.text_parser = text_parser
        self.llm_service = llm_service

    def extract_text(self, filename: str, file_bytes: bytes) -> str:
        return self.text_parser.extract_text(filename=filename, file_bytes=file_bytes)

    def extract_document(self, filename: str, file_bytes: bytes) -> ExtractedDocument:
        raw_text = self.extract_text(filename=filename, file_bytes=file_bytes)
        return self.llm_service.extract_structured_document(raw_text)
