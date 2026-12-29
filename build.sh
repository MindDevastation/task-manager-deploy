#!/usr/bin/env bash
# Dependency installation only. Runtime static assets and one-shot database
# migrations must be executed with the selected environment explicitly set.
set -euo pipefail
python -m pip install -r requirements.txt
