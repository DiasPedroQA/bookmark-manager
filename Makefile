# Makefile do Bookmark Manager.
#
# Uso: `make` (ou `make help`) lista os alvos.

.DEFAULT_GOAL := help

BACKEND := backend
VENV    := $(BACKEND)/.venv
PIP     := $(VENV)/bin/pip

.PHONY: help install doctor lint typecheck test test-frontend test-all coverage check serve ui clean
help:
	@echo "Alvos disponíveis:"
	@echo "  install         Cria/atualiza o .venv do backend"
	@echo "  doctor          Verifica pré-requisitos do ambiente"
	@echo "  lint            ruff check em todo o backend"
	@echo "  typecheck       mypy em todo o backend"
	@echo "  test            pytest (rápido)"
	@echo "  test-frontend   vitest (frontend)"
	@echo "  test-all        pytest + vitest"
	@echo "  coverage        pytest --cov + HTML em backend/htmlcov/"
	@echo "  check           lint + typecheck + test"
	@echo "  serve           uvicorn com reload em :8000"
	@echo "  ui              vite dev server em :5173"
	@echo "  clean           remove caches e artefatos"

install:
	@test -d $(VENV) || python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r $(BACKEND)/requirements-dev.txt

lint:
	cd $(BACKEND) && .venv/bin/ruff check .

typecheck:
	cd $(BACKEND) && .venv/bin/mypy .

test:
	cd $(BACKEND) && .venv/bin/pytest

coverage:
	cd $(BACKEND) && .venv/bin/pytest \
		--cov --cov-report=term-missing --cov-report=html

ui:
	cd frontend && npm run dev

check: clean lint typecheck test coverage

check-run: check serve

serve:
	cd $(BACKEND) && .venv/bin/uvicorn backend.app.main:app --reload --app-dir ..

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache"   -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache"   -exec rm -rf {} + 2>/dev/null || true
	rm -rf $(BACKEND)/htmlcov $(BACKEND)/.coverage
