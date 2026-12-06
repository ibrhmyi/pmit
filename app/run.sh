#!/usr/bin/env bash
set -euo pipefail
APP_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
python3 -m pip install -r "$APP_DIR/requirements.txt"
PYTHONPATH="$APP_DIR" python3 -m pmit_app.build
python3 -m http.server "${PORT:-8000}" --bind "${HOST:-127.0.0.1}" --directory "$APP_DIR/dist"
