"""Command-line interface for the Aged Care Compliance Document Summariser."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import PROJECT_SLUG, __version__
from .config import Settings
from .evaluation import evaluate_dataset
from .ingest import SUPPORTED_SUFFIXES, UnsupportedDocumentError
from .pipeline import process_file
from .report import render_markdown

ROOT = Path(__file__).resolve().parents[1]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aged-care-summariser",
        description="Summarise aged care compliance documents and extract "
        "obligations, risks, deadlines, responsibilities and action items.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("summarise", help="Summarise a single document")
    s.add_argument("document", type=Path, help="Path to .txt/.md/.pdf/.docx document")
    s.add_argument("--max-sentences", type=int, default=5)
    s.add_argument("--format", choices=["json", "markdown"], default="json")
    s.add_argument("--out", type=Path, default=None, help="Write output to this file")

    b = sub.add_parser("batch", help="Summarise every supported document in a folder")
    b.add_argument("--data", type=Path, default=ROOT / "data" / "samples")
    b.add_argument("--out", type=Path, default=ROOT / "output")
    b.add_argument("--max-sentences", type=int, default=5)

    e = sub.add_parser("evaluate", help="Evaluate extraction against the synthetic gold set")
    e.add_argument("--gold", type=Path, default=ROOT / "data" / "gold" / "gold.json")
    e.add_argument("--out", type=Path, default=None)

    r = sub.add_parser("run", help="Run the default demo (batch over sample data)")
    r.add_argument("--data", type=Path, default=ROOT / "data" / "samples")
    r.add_argument("--out", type=Path, default=ROOT / "output")

    sub.add_parser("version", help="Print the version and exit")
    return parser


def _cmd_summarise(args: argparse.Namespace) -> int:
    if args.max_sentences < 1:
        print("error: --max-sentences must be >= 1", file=sys.stderr)
        return 2
    try:
        result = process_file(
            args.document,
            max_sentences=args.max_sentences,
            settings=Settings.from_env(),
        )
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except (UnsupportedDocumentError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    rendered = (
        render_markdown(result)
        if args.format == "markdown"
        else json.dumps(result.model_dump(), indent=2)
    )
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(rendered)
    return 0


def _cmd_batch(args: argparse.Namespace) -> int:
    data_dir: Path = args.data
    if not data_dir.is_dir():
        print(f"error: data directory not found: {data_dir}", file=sys.stderr)
        return 2
    documents = sorted(
        p for p in data_dir.iterdir() if p.suffix.lower() in SUPPORTED_SUFFIXES
    )
    if not documents:
        print(f"error: no supported documents in {data_dir}", file=sys.stderr)
        return 1

    max_sentences = getattr(args, "max_sentences", 5)
    args.out.mkdir(parents=True, exist_ok=True)
    index = []
    for doc in documents:
        result = process_file(
            doc, max_sentences=max_sentences, settings=Settings.from_env()
        )
        out_file = args.out / f"{doc.stem}.json"
        out_file.write_text(json.dumps(result.model_dump(), indent=2), encoding="utf-8")
        (args.out / f"{doc.stem}.md").write_text(render_markdown(result), encoding="utf-8")
        index.append({"document": doc.name, "counts": result.counts})

    summary = {"processed": len(documents), "documents": index}
    (args.out / "index.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


def _cmd_evaluate(args: argparse.Namespace) -> int:
    if not args.gold.exists():
        print(f"error: gold file not found: {args.gold}", file=sys.stderr)
        return 2
    report = evaluate_dataset(args.gold)
    rendered = json.dumps(report, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(rendered)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.cmd == "version":
        print(f"{PROJECT_SLUG} {__version__}")
        return 0
    if args.cmd == "summarise":
        return _cmd_summarise(args)
    if args.cmd in {"batch", "run"}:
        return _cmd_batch(args)
    if args.cmd == "evaluate":
        return _cmd_evaluate(args)
    parser.error(f"unknown command: {args.cmd}")  # pragma: no cover
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
