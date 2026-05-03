.PHONY: build data site

# Regenerate JSON from CSVs in repo root (stdlib only; no venv required).
data:
	python3 generate_data.py

# Full static site → docs/ (run from repo root).
build: data
	cd site && npm install && npm run build
