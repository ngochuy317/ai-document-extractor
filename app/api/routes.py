from functools import lru_cache

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from app.core.config import get_settings
from app.schemas.document import ExtractedDocument, UploadResponse
from app.services.export_service import ExportService
from app.services.extraction_service import ExtractionService
from app.services.llm_service import LLMExtractionService
from app.services.text_parser import TextParser, UnsupportedFileTypeError


router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@lru_cache
def get_extraction_service() -> ExtractionService:
    settings = get_settings()
    return ExtractionService(
        text_parser=TextParser(),
        llm_service=LLMExtractionService(settings=settings),
    )


@lru_cache
def get_export_service() -> ExportService:
    return ExportService()


@router.get("/", response_class=HTMLResponse)
@router.get("/ui", response_class=HTMLResponse)
def root(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "title": get_settings().app_name},
    )


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    extraction_service: ExtractionService = Depends(get_extraction_service),
) -> UploadResponse:
    file_bytes = await file.read()
    try:
        raw_text = extraction_service.extract_text(filename=file.filename or "document", file_bytes=file_bytes)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return UploadResponse(
        filename=file.filename or "document",
        content_type=file.content_type or "application/octet-stream",
        raw_text=raw_text,
    )


@router.post("/extract", response_model=ExtractedDocument)
async def extract_document(
    file: UploadFile = File(...),
    extraction_service: ExtractionService = Depends(get_extraction_service),
) -> ExtractedDocument:
    file_bytes = await file.read()
    try:
        return extraction_service.extract_document(filename=file.filename or "document", file_bytes=file_bytes)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/extract/export")
async def export_document(
    file: UploadFile = File(...),
    export_format: str = Form("json"),
    extraction_service: ExtractionService = Depends(get_extraction_service),
    export_service: ExportService = Depends(get_export_service),
) -> StreamingResponse:
    if export_format not in {"json", "csv"}:
        raise HTTPException(status_code=400, detail="export_format must be json or csv.")

    file_bytes = await file.read()
    try:
        document = extraction_service.extract_document(filename=file.filename or "document", file_bytes=file_bytes)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if export_format == "json":
        content = export_service.to_json_bytes(document)
        media_type = "application/json"
    else:
        content = export_service.to_csv_bytes(document)
        media_type = "text/csv"

    headers = {
        "Content-Disposition": f'attachment; filename="{export_service.filename_for(file.filename or "document", export_format)}"'
    }
    return StreamingResponse(iter([content]), media_type=media_type, headers=headers)
