"""Evaluation harness for the extraction rules.

Measures precision, recall and F1 of each extraction category against a gold
annotation file. The gold set shipped in ``data/gold/`` is **synthetic** and
clearly labelled as such — the metrics it produces describe behaviour on
hand-written example documents, not real-world aged care performance.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from .extractors import extract_findings
from .ingest import split_sentences


@dataclass
class CategoryMetrics:
    category: str
    true_positives: int
    false_positives: int
    false_negatives: int

    @property
    def precision(self) -> float:
        denom = self.true_positives + self.false_positives
        return round(self.true_positives / denom, 3) if denom else 0.0

    @property
    def recall(self) -> float:
        denom = self.true_positives + self.false_negatives
        return round(self.true_positives / denom, 3) if denom else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return round(2 * p * r / (p + r), 3) if (p + r) else 0.0

    def to_dict(self) -> dict:
        data = asdict(self)
        data.update(precision=self.precision, recall=self.recall, f1=self.f1)
        return data


def _predicted_pairs(text: str) -> set[tuple[int, str]]:
    sentences = split_sentences(text)
    return {(f.sentence_index, f.category) for f in extract_findings(sentences)}


def evaluate_case(text: str, gold: list[dict]) -> dict[str, CategoryMetrics]:
    """Evaluate one document against its gold ``(sentence_index, category)`` labels."""

    predicted = _predicted_pairs(text)
    expected = {(int(item["sentence_index"]), item["category"]) for item in gold}

    categories = {cat for _, cat in predicted} | {cat for _, cat in expected}
    metrics: dict[str, CategoryMetrics] = {}
    for category in sorted(categories):
        pred = {idx for idx, cat in predicted if cat == category}
        exp = {idx for idx, cat in expected if cat == category}
        metrics[category] = CategoryMetrics(
            category=category,
            true_positives=len(pred & exp),
            false_positives=len(pred - exp),
            false_negatives=len(exp - pred),
        )
    return metrics


def evaluate_dataset(gold_path: Path) -> dict:
    """Run evaluation across every case in a gold JSON file.

    The gold file is a list of ``{"document": "<path>", "labels": [...]}``
    entries, where each label is ``{"sentence_index": int, "category": str}``.
    """

    cases = json.loads(gold_path.read_text(encoding="utf-8"))
    root = gold_path.parent
    totals: dict[str, CategoryMetrics] = {}

    for case in cases:
        doc_path = (root / case["document"]).resolve()
        text = doc_path.read_text(encoding="utf-8")
        for category, metric in evaluate_case(text, case["labels"]).items():
            agg = totals.setdefault(
                category, CategoryMetrics(category, 0, 0, 0)
            )
            agg.true_positives += metric.true_positives
            agg.false_positives += metric.false_positives
            agg.false_negatives += metric.false_negatives

    return {
        "dataset": "SYNTHETIC — hand-written sample documents, not real-world data",
        "case_count": len(cases),
        "per_category": {cat: m.to_dict() for cat, m in sorted(totals.items())},
    }
