# AI Document Automation Prototype

Small FastAPI-based prototype for document processing workflows in an import/export business context.

The app accepts PDF or TXT documents, extracts raw text, sends the content to OpenAI for structured extraction, validates the output with Pydantic, and supports JSON or CSV export.

## Features

- FastAPI backend with Swagger docs
- PDF and TXT upload support
- OpenAI extraction with `gpt-4o-mini`
- Pydantic validation for clean structured output
- Simple browser UI at `/`
- JSON and CSV export
- Dockerized startup
- Mock extraction fallback when `OPENAI_API_KEY` is not configured

## Architecture Flow

```text
Upload Document
        ->
Extract Raw Text
        ->
AI Extraction
        ->
Pydantic Validation
        ->
Display Result
        ->
Export JSON/CSV
```

## Project Structure

```text
prototype/
├── app/
│   ├── api/routes.py
│   ├── core/config.py
│   ├── schemas/document.py
│   ├── services/
│   │   ├── export_service.py
│   │   ├── extraction_service.py
│   │   ├── llm_service.py
│   │   └── text_parser.py
│   ├── templates/index.html
│   └── main.py
├── docs/
├── samples/sample_invoice.txt
├── tests/test_services.py
├── .env.example
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── streamlit_app.py
```

## Local Setup

1. Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Configure environment variables:

```bash
cp .env.example .env
```

3. Run the API:

```bash
uvicorn app.main:app --reload
```

4. Open:

- UI: `http://127.0.0.1:8000/`
- Swagger: `http://127.0.0.1:8000/docs`

## Optional Streamlit UI

```bash
streamlit run streamlit_app.py
```

## Docker Setup

Build:

```bash
docker build -t document-automation-prototype .
```

Run:

```bash
docker run --rm -p 8000:8000 --env-file .env document-automation-prototype
```

Then open `http://127.0.0.1:8000/docs` or `http://127.0.0.1:8000/`.

## Docker Compose Setup

Start the app:

```bash
cp .env.example .env
docker compose up --build
```

Run in background:

```bash
docker compose up --build -d
```

Stop:

```bash
docker compose down
```

Then open `http://127.0.0.1:8000/docs` or `http://127.0.0.1:8000/`.

## API Endpoints

### `POST /upload`

Accepts `multipart/form-data` with a `file` field and returns extracted raw text.

### `POST /extract`

Accepts `multipart/form-data` with a `file` field and returns structured JSON.

### `POST /extract/export`

Accepts `multipart/form-data` with:

- `file`
- `export_format` as `json` or `csv`

Returns a downloadable file.

## Sample Request

```bash
curl -X POST "http://127.0.0.1:8000/extract" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@samples/sample_invoice.txt"
```

## Sample Response

```json
{
  "document_type": "invoice",
  "extraction_mode": "mock",
  "invoice_number": "INV-001",
  "purchase_order_number": null,
  "supplier": "ABC Supplier Ltd.",
  "customer": "BigC",
  "document_date": "2026-05-26",
  "currency": "USD",
  "items": [
    {
      "name": "Rice",
      "quantity": 100.0,
      "unit": "kg",
      "unit_price": 2.5,
      "amount": 250.0
    }
  ],
  "total_amount": 250.0
}
```

## Screenshots

### Browser UI

![Browser UI](docs/ui-preview.svg)

### Swagger Docs

![Swagger Preview](docs/swagger-preview.svg)

## Notes About OpenAI Usage

- Default model: `gpt-4o-mini`
- If `OPENAI_API_KEY` is available, the app calls OpenAI for extraction
- If no key is configured, the app falls back to a deterministic mock extractor for demos and local testing

## Future Improvements

- Better prompt tuning for packing lists and purchase orders
- Native Excel export
- Async background processing for larger files
- OCR support for scanned PDFs
- Unit and integration test expansion
