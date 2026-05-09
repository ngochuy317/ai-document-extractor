from io import BytesIO


class UnsupportedFileTypeError(ValueError):
    pass


class TextParser:
    supported_suffixes = {".pdf", ".txt"}

    def extract_text(self, filename: str, file_bytes: bytes) -> str:
        lower_name = filename.lower()
        if lower_name.endswith(".pdf"):
            return self._extract_pdf_text(file_bytes)
        if lower_name.endswith(".txt"):
            return self._extract_txt_text(file_bytes)
        raise UnsupportedFileTypeError("Only PDF and TXT files are supported.")

    def _extract_pdf_text(self, file_bytes: bytes) -> str:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("pypdf package is required for PDF extraction.") from exc
        reader = PdfReader(BytesIO(file_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(page.strip() for page in pages if page.strip())
        return text.strip()

    def _extract_txt_text(self, file_bytes: bytes) -> str:
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                return file_bytes.decode(encoding).strip()
            except UnicodeDecodeError:
                continue
        return file_bytes.decode(errors="ignore").strip()
