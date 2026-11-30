#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

pip install -q -r requirements-dev.txt
ruff check .
pytest
python -m src.cli run
python -m src.cli evaluate
echo "OK: aged-care-compliance-document-summariser"
