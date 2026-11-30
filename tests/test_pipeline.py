import pytest

from src.models import SummaryResponse
from src.pipeline import process_file, process_text

SAMPLE = (
    "The provider must report serious incidents within 24 hours. "
    "The registered nurse is responsible for the clinical response. "
    "Failure to report is a non-compliance that may attract penalties. "
    "Staff must document the incident and notify the manager."
)


def test_process_text_returns_structured_result():
    result = process_text(SAMPLE, title="demo", max_sentences=2)
    assert isinstance(result, SummaryResponse)
    assert result.title == "demo"
    assert result.sentence_count == 4
    assert len(result.summary) <= 2
    assert result.counts["obligation"] >= 1
    assert result.counts["deadline"] >= 1
    assert result.counts["risk"] >= 1
    assert result.disclaimer


def test_process_text_rejects_empty():
    with pytest.raises(ValueError):
        process_text("   ")


def test_process_file(tmp_path):
    doc = tmp_path / "policy.md"
    doc.write_text("# Policy\n\nThe provider must act within 7 days.", encoding="utf-8")
    result = process_file(doc, max_sentences=3)
    assert result.title == "policy"
    assert result.counts["deadline"] >= 1


def test_process_file_empty(tmp_path):
    doc = tmp_path / "empty.txt"
    doc.write_text("   ", encoding="utf-8")
    with pytest.raises(ValueError):
        process_file(doc)


def test_counts_cover_all_categories():
    result = process_text("Nothing of note happened here.")
    assert set(result.counts) == {
        "obligation",
        "risk",
        "deadline",
        "responsibility",
        "action",
    }
