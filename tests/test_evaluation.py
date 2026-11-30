from pathlib import Path

from src.evaluation import CategoryMetrics, evaluate_case, evaluate_dataset

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "gold" / "gold.json"


def test_category_metrics_math():
    m = CategoryMetrics("obligation", true_positives=3, false_positives=1, false_negatives=1)
    assert m.precision == 0.75
    assert m.recall == 0.75
    assert m.f1 == 0.75


def test_category_metrics_zero_division():
    m = CategoryMetrics("risk", 0, 0, 0)
    assert m.precision == 0.0
    assert m.recall == 0.0
    assert m.f1 == 0.0


def test_evaluate_case_perfect():
    text = "The provider must act. The weather was nice."
    gold = [{"sentence_index": 0, "category": "obligation"}]
    metrics = evaluate_case(text, gold)
    assert metrics["obligation"].f1 == 1.0


def test_evaluate_dataset_runs_on_shipped_gold():
    report = evaluate_dataset(GOLD)
    assert report["case_count"] == 2
    assert "SYNTHETIC" in report["dataset"]
    # Obligations are detected with high fidelity on the synthetic gold set.
    assert report["per_category"]["obligation"]["recall"] == 1.0
    # Every category is reported.
    assert set(report["per_category"]) >= {
        "obligation",
        "risk",
        "deadline",
        "responsibility",
        "action",
    }
