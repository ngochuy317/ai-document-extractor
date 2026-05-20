import json

import streamlit as st

from app.core.config import get_settings
from app.services.extraction_service import ExtractionService
from app.services.llm_service import LLMExtractionService
from app.services.text_parser import TextParser, UnsupportedFileTypeError


settings = get_settings()
service = ExtractionService(TextParser(), LLMExtractionService(settings=settings))

st.set_page_config(page_title="Prototype", page_icon=":page_facing_up:", layout="wide")
st.title("AI Document Automation Prototype")
st.caption("Upload an invoice, packing list, or purchase order in PDF or TXT format.")

uploaded_file = st.file_uploader("Choose a document", type=["pdf", "txt"])

if uploaded_file:
    try:
        result = service.extract_document(uploaded_file.name, uploaded_file.getvalue())
        st.subheader("Structured Output")
        st.json(json.loads(result.model_dump_json()))
        st.download_button(
            label="Download JSON",
            data=result.model_dump_json(indent=2),
            file_name=f"{uploaded_file.name.rsplit('.', 1)[0]}_extracted.json",
            mime="application/json",
        )
    except UnsupportedFileTypeError as exc:
        st.error(str(exc))
