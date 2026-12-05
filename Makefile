.PHONY: lint typecheck coverage check
ALVOS_QUALIDADE := app/services/busca_arquivos tests

lint:
	cd backend && . .venv/bin/activate && ruff check $(ALVOS_QUALIDADE)

typecheck:
	cd backend && . .venv/bin/activate && mypy app/services/busca_arquivos

coverage:
	cd backend && . .venv/bin/activate && pytest --cov=app --cov-report=term-missing

check: lint typecheck coverage