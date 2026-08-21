#!/usr/bin/env bash
# Runs the full pipeline: generate raw data -> load/clean into SQLite.
# Launch the app separately afterwards with: streamlit run app/streamlit_app.py
set -euo pipefail
cd "$(dirname "$0")"
source venv/bin/activate
python scripts/generate_data.py
python scripts/load_to_sql.py
