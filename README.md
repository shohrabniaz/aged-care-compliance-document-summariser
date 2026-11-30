# Aged Care Compliance Document Summariser

**Author:** Md Shohrab Hossen Niaz
**Academic brief:** MICT Academic — "Aged Care Compliance Document Summariser"

A working prototype that summarises long aged care compliance documents and
extracts the things staff most often need to act on: **obligations, risks,
deadlines, responsibilities and action items**. It runs fully offline as a CLI
and as an HTTP API.

> ⚠️ **Decision support only.** Output is generated with transparent heuristics
> and may be incomplete or wrong. A qualified staff member must review the
> source document before relying on any output for compliance decisions. This
> tool does not provide legal or clinical advice.

## What it does

Aged care providers must review long policies, procedures, quality standards,
audit reports and incident guidelines. Important obligations, reporting
deadlines, risk controls and required actions are easy to miss because the
documents are long and dense. This tool:

1. **Ingests** a document (`.txt`, `.md`, and `.pdf`/`.docx` when the optional
   parsers are installed), strips Markdown/HTML noise, and splits it into
   sentences.
2. **Summarises** it extractively — it selects the most salient sentences using
   term-frequency scoring, with a small boost for sentences carrying compliance
   cues. The summary keeps the document's original order so it reads naturally.
3. **Extracts** findings in five categories using auditable, rule-based matching
   (cue words + regular expressions):
   - **Obligations** — `must`, `shall`, `required to`, `mandatory`, `comply with`, …
   - **Risks** — `risk`, `hazard`, `non-compliance`, `breach`, `penalty`, `failure to`, …
   - **Deadlines** — `within 24 hours`, `no later than …`, `quarterly`, explicit dates, …
   - **Responsibilities** — a role (`registered nurse`, `facility manager`, `the provider`, …) plus an accountability cue.
   - **Action items** — `ensure`, `review`, `report`, `notify`, `escalate`, `document`, …
4. **Reports** the result as structured JSON or a readable Markdown brief.
5. **Evaluates** the extraction rules against a small, hand-labelled gold set
   and reports precision/recall/F1 per category.

Rules are used instead of an opaque model so every finding is explainable and
traceable to the cue that triggered it — a deliberate responsible-AI choice for
a compliance setting. An optional LLM backend can be wired in via environment
variables, but the local engine is always the default.

## Architecture

```
src/
  ingest.py       Load documents; strip markup; split into sentences
  summariser.py   Deterministic extractive summarisation (TF scoring)
  extractors.py   Rule-based obligation/risk/deadline/responsibility/action extraction
  pipeline.py     Orchestrates ingest -> summarise -> extract -> structured result
  models.py       Pydantic models + input validation (request/response/findings)
  report.py       Render a result as a Markdown compliance brief
  evaluation.py   Precision/recall/F1 against the synthetic gold set
  config.py       Settings resolved from environment variables
  api.py          FastAPI service (JSON, file upload, Markdown)
  cli.py          Command-line interface

data/
  samples/        Synthetic sample compliance documents (clearly labelled)
  gold/           Synthetic, hand-labelled documents + gold.json for evaluation

tests/            pytest suite (unit, integration, API, CLI, evaluation)
```

The pipeline is pure Python with no network calls, so the same input always
produces the same output and CI is fully reproducible.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt # or requirements.txt for runtime only
```

Copy the example environment file if you want to change defaults (none are
required):

```bash
cp .env.example .env
```

## Run

### CLI

```bash
# Summarise one document as JSON (default) or Markdown
python -m src.cli summarise data/samples/incident_management_policy.md --format markdown

# Summarise every document in a folder, writing JSON + Markdown to ./output
python -m src.cli batch --data data/samples --out output

# Run the default demo over the bundled sample data
python -m src.cli run

# Evaluate the extraction rules against the synthetic gold set
python -m src.cli evaluate

python -m src.cli version
```

### HTTP API

```bash
uvicorn src.api:app --reload
```

Then:

```bash
curl -s localhost:8000/health

curl -s localhost:8000/summarise \
  -H 'content-type: application/json' \
  -d '{"text": "The provider must report serious incidents within 24 hours.", "max_sentences": 3}'

# Upload a document file
curl -s -F 'file=@data/samples/medication_management_procedure.md' \
  localhost:8000/summarise/file
```

Interactive docs are served at `http://localhost:8000/docs`.

## Test & lint

```bash
ruff check .   # lint
pytest         # tests
```

`automation/run.sh` (POSIX) and `automation/run.ps1` (Windows) run install +
lint + tests + demo + evaluation in one step. GitHub Actions runs lint and the
test suite on every push and pull request across Python 3.10–3.12
(`.github/workflows/ci.yml`).

## Deploy

A `Dockerfile` builds a container that serves the API:

```bash
docker build -t aged-care-summariser .
docker run -p 8000:8000 aged-care-summariser
# open http://localhost:8000/health
```

The image installs only runtime dependencies, runs `uvicorn`, and includes a
container healthcheck against `/health`.

## Data & honesty note

All documents in `data/` are **synthetic**. They were written for this project
to paraphrase general aged care compliance concepts in invented wording; they
are not real policies and must not be treated as authoritative. The evaluation
in `data/gold/` is likewise synthetic and hand-labelled.

**The evaluation metrics describe behaviour on these hand-written example
documents only. They are not real-world accuracy figures and must not be
presented as such.** On the current synthetic gold set, obligations, deadlines
and responsibilities are detected reliably, while `risk` and `action` show some
false positives/negatives (e.g. the word "risk" inside "risk register", or
past-tense verbs like "reported" that the whole-word rules intentionally skip).

## Limitations

- **Heuristic extraction.** Rules match cue words and patterns; they miss
  obligations phrased without a cue and can over-match (e.g. "risk register").
  Always review against the source.
- **Extractive, not abstractive.** The summary reuses existing sentences; it
  does not paraphrase or infer.
- **English only**, and tuned to Australian aged care terminology in the
  samples.
- **Sentence splitting** is lightweight and may mis-split unusual formatting,
  tables, or scanned PDFs.
- **No persistence or auth** in the API — it is a prototype, not a hardened
  production service. Add authentication, rate limiting and audit logging
  before any real deployment.
- **The optional LLM backend is a stub hook**; the shipped engine is the local
  deterministic one.

## Supporting material (original project pack)

The academic design and submission artefacts are retained alongside the code:

- `01_Design/` — design and method notes
- `02_Evaluation/` — evaluation scorecard workbook
- `evidence/` — baseline evidence model
- `Final_Submission/` — report, slides, appendices
