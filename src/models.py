"""Structured data models for the summariser pipeline.

All models are Pydantic v2 models so they serialise cleanly to JSON for the
CLI and the HTTP API, and give us input validation for free.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator

# Hard limits used for input validation. These keep the deterministic engine
# fast and protect the API from accidentally huge payloads.
MAX_DOCUMENT_CHARS = 500_000
MAX_SUMMARY_SENTENCES = 30


class Category(str, Enum):
    """Categories of compliance information we extract from a document."""

    OBLIGATION = "obligation"
    RISK = "risk"
    DEADLINE = "deadline"
    RESPONSIBILITY = "responsibility"
    ACTION = "action"


class Finding(BaseModel):
    """A single extracted item of interest within a document."""

    category: Category
    text: str = Field(description="The sentence the finding was extracted from.")
    cue: str = Field(description="The word or phrase that triggered the match.")
    sentence_index: int = Field(ge=0, description="Index of the sentence in the document.")
    evidence: str | None = Field(
        default=None,
        description="Supporting span (e.g. the matched deadline phrase), when available.",
    )

    model_config = {"use_enum_values": True}


class SummaryRequest(BaseModel):
    """Request body for summarising raw document text via the API."""

    text: str = Field(min_length=1, description="Raw document text to summarise.")
    title: str | None = Field(default=None, description="Optional document title.")
    max_sentences: int = Field(
        default=5,
        ge=1,
        le=MAX_SUMMARY_SENTENCES,
        description="Number of sentences to keep in the extractive summary.",
    )

    @field_validator("text")
    @classmethod
    def _text_not_too_long(cls, value: str) -> str:
        if len(value) > MAX_DOCUMENT_CHARS:
            raise ValueError(
                f"document text exceeds {MAX_DOCUMENT_CHARS} characters "
                f"({len(value)} received)"
            )
        if not value.strip():
            raise ValueError("document text must not be blank")
        return value


class SummaryResponse(BaseModel):
    """Structured result for a single document."""

    title: str
    engine: str = Field(description="Which summarisation backend produced this result.")
    sentence_count: int = Field(ge=0)
    summary: list[str] = Field(description="Extractive summary, most salient sentences in order.")
    findings: list[Finding]
    counts: dict[str, int] = Field(description="Number of findings per category.")
    disclaimer: str = Field(
        description="Responsible-AI note reminding users this is decision support, not advice."
    )
