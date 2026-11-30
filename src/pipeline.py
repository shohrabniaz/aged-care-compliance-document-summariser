"""Orchestrates the end-to-end summarisation pipeline for one document."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from .config import RESPONSIBLE_AI_DISCLAIMER, Settings
from .extractors import extract_findings
from .ingest import read_document, split_sentences
from .models import Category, SummaryResponse
from .summariser import summarise


def process_text(
    text: str,
    *,
    title: str = "document",
    max_sentences: int = 5,
    settings: Settings | None = None,
) -> SummaryResponse:
    """Run ingestion, summarisation and extraction over raw document text."""

    if not text or not text.strip():
        raise ValueError("document text must not be empty")

    settings = settings or Settings()
    sentences = split_sentences(text)
    summary = summarise(sentences, max_sentences=max_sentences)
    findings = extract_findings(sentences)

    counts: Counter[str] = Counter(f.category for f in findings)
    counts_by_name = {category.value: counts.get(category.value, 0) for category in Category}

    return SummaryResponse(
        title=title,
        engine=settings.engine,
        sentence_count=len(sentences),
        summary=summary,
        findings=findings,
        counts=counts_by_name,
        disclaimer=RESPONSIBLE_AI_DISCLAIMER,
    )


def process_file(
    path: Path,
    *,
    max_sentences: int = 5,
    settings: Settings | None = None,
) -> SummaryResponse:
    """Load a document from disk and summarise it."""

    text = read_document(path)
    if not text.strip():
        raise ValueError(f"document is empty: {path}")
    return process_text(
        text,
        title=path.stem.replace("_", " "),
        max_sentences=max_sentences,
        settings=settings,
    )
