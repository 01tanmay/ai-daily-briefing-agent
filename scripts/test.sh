#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
if [[ -x .venv/bin/python && -z "${CI:-}" ]]; then PYTHON=.venv/bin/python; fi
"$PYTHON" -m compileall -q briefing tests scripts
"$PYTHON" -m unittest discover -s tests -v
"$PYTHON" -m briefing.cli --source fixture --date 2026-11-28 --output output/ci-smoke
"$PYTHON" -c 'import json; from pathlib import Path; p=Path("output/ci-smoke"); assert len(json.loads((p/"briefing.json").read_text())["actions"])==2; assert (p/"briefing.html").is_file()'
