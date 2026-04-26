.PHONY: install test lint

install:
	cd server && python3 -m venv .venv && . .venv/bin/activate && pip install -e . && pip install pytest pytest-asyncio respx ruff

test:
	cd server && . .venv/bin/activate && python -m pytest tests/ -q

lint:
	cd server && . .venv/bin/activate && ruff check app/openpaper_brain app/openpaper_coworker app/openpaper_sync app/api/brain_api.py && python -m mypy app/openpaper_brain app/openpaper_coworker app/openpaper_sync --no-error-summary 2>/dev/null || true
