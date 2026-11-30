"""Document ingestion: load text from files and split it into sentences.

Supported formats out of the box are plain text (``.txt``) and Markdown
(``.md``). PDF (``.pdf``) and Word (``.docx``) are supported when the optional
``pypdf`` / ``python-docx`` packages are installed; if they are missing we raise
a clear, actionable error instead of failing obscurely.
"""

from __future__ import annotations

import io
import re
from pathlib import Path

SUPPORTED_SUFFIXES = {".txt", ".md", ".markdown", ".pdf", ".docx"}

# Abbreviations that should not be treated as sentence terminators.
_ABBREVIATIONS = {"e.g", "i.e", "etc", "vs", "no", "mr", "mrs", "ms", "dr", "approx"}

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])")
_WHITESPACE = re.compile(r"[ \t]+")
_MARKDOWN_NOISE = re.compile(r"^[#>\-\*\s]+")
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


class UnsupportedDocumentError(ValueError):
    """Raised when a document type cannot be read."""


def read_document(path: Path) -> str:
    """Read raw text from a document, dispatching on file extension."""

    if not path.exists():
        raise FileNotFoundError(f"document not found: {path}")
    if not path.is_file():
        raise UnsupportedDocumentError(f"not a file: {path}")

    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".markdown"}:
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".pdf":
        return _read_pdf(path)
    if suffix == ".docx":
        return _read_docx(path)
    raise UnsupportedDocumentError(
        f"unsupported document type {suffix!r}; supported: "
        f"{', '.join(sorted(SUPPORTED_SUFFIXES))}"
    )


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise UnsupportedDocumentError(
            "reading PDF files requires the optional 'pypdf' package "
            "(pip install pypdf)"
        ) from exc
    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _read_docx(path: Path) -> str:
    try:
        import docx
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise UnsupportedDocumentError(
            "reading .docx files requires the optional 'python-docx' package "
            "(pip install python-docx)"
        ) from exc
    document = docx.Document(str(path))
    return "\n".join(p.text for p in document.paragraphs)


def read_document_bytes(filename: str, data: bytes) -> str:
    """Read document text from in-memory bytes, dispatching on the filename.

    Used by the HTTP API for uploaded files so we never touch the filesystem.
    """

    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md", ".markdown", ""}:
        return data.decode("utf-8", errors="replace")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise UnsupportedDocumentError(
                "reading PDF files requires the optional 'pypdf' package"
            ) from exc
        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == ".docx":
        try:
            import docx
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise UnsupportedDocumentError(
                "reading .docx files requires the optional 'python-docx' package"
            ) from exc
        document = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in document.paragraphs)
    raise UnsupportedDocumentError(
        f"unsupported document type {suffix!r}; supported: "
        f"{', '.join(sorted(SUPPORTED_SUFFIXES))}"
    )


def normalise(text: str) -> str:
    """Collapse Markdown markup and redundant whitespace into clean prose."""

    text = _HTML_COMMENT.sub("", text)
    lines = []
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        is_structural = bool(re.match(r"^[#>\-\*]", stripped))
        line = _MARKDOWN_NOISE.sub("", stripped).strip()
        if not line:
            continue
        # Headings and list markers get their own sentence terminator so they
        # do not merge into the following paragraph.
        if is_structural and line[-1] not in ".!?:":
            line += "."
        lines.append(line)
    joined = " ".join(lines)
    return _WHITESPACE.sub(" ", joined).strip()


def split_sentences(text: str) -> list[str]:
    """Split text into sentences using a lightweight, dependency-free splitter."""

    cleaned = normalise(text)
    if not cleaned:
        return []

    # Protect known abbreviations so they are not split on.
    protected = cleaned
    for abbr in _ABBREVIATIONS:
        protected = re.sub(
            rf"\b{re.escape(abbr)}\.",
            f"{abbr}<DOT>",
            protected,
            flags=re.IGNORECASE,
        )

    parts = _SENTENCE_BOUNDARY.split(protected)
    sentences: list[str] = []
    for part in parts:
        restored = part.replace("<DOT>", ".").strip()
        if restored:
            sentences.append(restored)
    return sentences
