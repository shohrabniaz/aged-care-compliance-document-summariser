import pytest

from src.ingest import (
    UnsupportedDocumentError,
    read_document,
    read_document_bytes,
    split_sentences,
)


def test_split_sentences_basic():
    text = "The provider must act. Staff should report issues! Is this clear?"
    assert split_sentences(text) == [
        "The provider must act.",
        "Staff should report issues!",
        "Is this clear?",
    ]


def test_split_sentences_strips_markdown_and_comments():
    text = "<!-- hidden note -->\n# Heading\n\nThe nurse must act within 24 hours."
    sentences = split_sentences(text)
    assert "hidden note" not in " ".join(sentences)
    assert "Heading." in sentences
    assert sentences[-1] == "The nurse must act within 24 hours."


def test_split_sentences_handles_abbreviations():
    text = "Report incidents e.g. falls within 24 hours. The manager reviews them."
    sentences = split_sentences(text)
    assert len(sentences) == 2
    assert sentences[0].startswith("Report incidents e.g. falls")


def test_split_sentences_empty():
    assert split_sentences("   \n  ") == []


def test_read_document_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_document(tmp_path / "nope.txt")


def test_read_document_unsupported(tmp_path):
    bad = tmp_path / "thing.exe"
    bad.write_bytes(b"\x00\x01")
    with pytest.raises(UnsupportedDocumentError):
        read_document(bad)


def test_read_document_txt(tmp_path):
    f = tmp_path / "doc.txt"
    f.write_text("Hello world.", encoding="utf-8")
    assert read_document(f) == "Hello world."


def test_read_document_bytes_markdown():
    assert "nurse" in read_document_bytes("x.md", b"The nurse must act.")


def test_read_document_bytes_unsupported():
    with pytest.raises(UnsupportedDocumentError):
        read_document_bytes("x.exe", b"data")
