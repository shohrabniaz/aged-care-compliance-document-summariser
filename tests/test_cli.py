import json

from src.cli import main


def test_version(capsys):
    assert main(["version"]) == 0
    out = capsys.readouterr().out
    assert "aged-care-compliance-document-summariser" in out


def test_summarise_json(tmp_path, capsys):
    doc = tmp_path / "p.md"
    doc.write_text("The provider must report incidents within 24 hours.", encoding="utf-8")
    assert main(["summarise", str(doc), "--max-sentences", "1"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["counts"]["obligation"] >= 1


def test_summarise_missing_file(tmp_path, capsys):
    rc = main(["summarise", str(tmp_path / "missing.md")])
    assert rc == 2
    assert "error" in capsys.readouterr().err


def test_summarise_bad_max_sentences(tmp_path, capsys):
    doc = tmp_path / "p.md"
    doc.write_text("Hello.", encoding="utf-8")
    assert main(["summarise", str(doc), "--max-sentences", "0"]) == 2


def test_batch(tmp_path, capsys):
    data = tmp_path / "data"
    data.mkdir()
    (data / "a.md").write_text("The provider must act within 7 days.", encoding="utf-8")
    out = tmp_path / "out"
    rc = main(["batch", "--data", str(data), "--out", str(out)])
    assert rc == 0
    assert (out / "a.json").exists()
    assert (out / "index.json").exists()


def test_batch_empty_dir(tmp_path):
    data = tmp_path / "empty"
    data.mkdir()
    assert main(["batch", "--data", str(data), "--out", str(tmp_path / "o")]) == 1


def test_evaluate(tmp_path, capsys):
    rc = main(["evaluate", "--out", str(tmp_path / "eval.json")])
    assert rc == 0
    report = json.loads((tmp_path / "eval.json").read_text())
    assert report["case_count"] == 2
