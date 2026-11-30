"""FastAPI service exposing the summariser over HTTP.

Endpoints:
    GET  /health          liveness probe
    POST /summarise       summarise raw document text (JSON body)
    POST /summarise/file  summarise an uploaded .txt/.md/.pdf/.docx file
"""

from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse

from . import __version__
from .config import Settings
from .ingest import UnsupportedDocumentError, read_document_bytes
from .models import MAX_DOCUMENT_CHARS, SummaryRequest, SummaryResponse
from .pipeline import process_text
from .report import render_markdown

app = FastAPI(
    title="Aged Care Compliance Document Summariser",
    version=__version__,
    description=(
        "Summarises aged care compliance documents and extracts key obligations, "
        "risks, deadlines, responsibilities and action items. Decision support only."
    ),
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.post("/summarise", response_model=SummaryResponse)
def summarise_text(request: SummaryRequest) -> SummaryResponse:
    settings = Settings.from_env()
    try:
        return process_text(
            request.text,
            title=request.title or "document",
            max_sentences=request.max_sentences,
            settings=settings,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/summarise/file", response_model=SummaryResponse)
async def summarise_file(
    file: UploadFile = File(...),
    max_sentences: int = 5,
) -> SummaryResponse:
    raw = await file.read()
    if len(raw) > MAX_DOCUMENT_CHARS:
        raise HTTPException(status_code=413, detail="uploaded file is too large")
    if max_sentences < 1:
        raise HTTPException(status_code=422, detail="max_sentences must be >= 1")
    try:
        text = read_document_bytes(file.filename or "upload.txt", raw)
    except UnsupportedDocumentError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    try:
        return process_text(
            text,
            title=(file.filename or "document"),
            max_sentences=max_sentences,
            settings=Settings.from_env(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/summarise/markdown", response_class=PlainTextResponse)
def summarise_markdown(request: SummaryRequest) -> str:
    settings = Settings.from_env()
    try:
        result = process_text(
            request.text,
            title=request.title or "document",
            max_sentences=request.max_sentences,
            settings=settings,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return render_markdown(result)
