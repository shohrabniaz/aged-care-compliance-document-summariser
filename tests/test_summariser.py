import pytest

from src.summariser import summarise


def test_returns_all_when_fewer_than_max():
    sentences = ["One sentence.", "Two sentences."]
    assert summarise(sentences, max_sentences=5) == sentences


def test_empty_input():
    assert summarise([], max_sentences=3) == []


def test_respects_max_sentences_and_order():
    sentences = [
        "The provider must report incidents within 24 hours.",
        "The garden was green and the sky was blue.",
        "Staff must report incidents and document the incident record.",
        "Lunch was served at noon in the dining hall.",
        "Incidents must be escalated to the manager immediately.",
    ]
    result = summarise(sentences, max_sentences=2)
    assert len(result) == 2
    # Output preserves original document order.
    indices = [sentences.index(s) for s in result]
    assert indices == sorted(indices)


def test_invalid_max_sentences():
    with pytest.raises(ValueError):
        summarise(["x."], max_sentences=0)


def test_is_deterministic():
    sentences = [
        "The provider must maintain records.",
        "Staff should review the risk register regularly.",
        "The facility manager is accountable for compliance.",
        "Residents enjoyed the afternoon activities.",
    ]
    first = summarise(sentences, max_sentences=2)
    second = summarise(sentences, max_sentences=2)
    assert first == second
