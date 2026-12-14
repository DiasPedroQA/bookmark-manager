BOOKMARK_HOST ?= 127.0.0.1

# Makefile do Bookmark Manager.
#
# Uso: `make` (ou `make help`) lista os alvos.

.DEFAULT_GOAL := help

BACKEND := backend
VENV    := $(BACKEND)/.venv
PIP     := $(VENV)/bin/pip

.PHONY: help install format lint typecheck test test-frontend test-all coverage check serve ui run run-api-only arch clean
help:
	@echo "Alvos disponíveis:"
	@echo "  install         Cria/atualiza o .venv do backend"
	@echo "  format          Formata o backend"
	@echo "  doctor          Verifica pré-requisitos do ambiente"
	@echo "  lint            ruff check em todo o backend"
	@echo "  typecheck       mypy em todo o backend"
	@echo "  test            pytest (rápido)"
	@echo "  test-frontend   vitest (frontend)"
	@echo "  test-all        pytest + vitest"
	@echo "  coverage        pytest --cov + HTML em backend/htmlcov/"
	@echo "  check           lint + typecheck + test"
	@echo "  serve           uvicorn com reload em :8000"
	@echo "  run             uvicorn em :8080"
	@echo "  run-api-only    uvicorn sem UI"
	@echo "  arch            contratos de importação"
	@echo "  ui              vite dev server em :5173"
	@echo "  clean           remove caches e artefatos"

install:
	cd $(BACKEND) && python3 -m venv .venv
	cd $(BACKEND) && .venv/bin/pip install --upgrade pip
	cd $(BACKEND) && .venv/bin/pip install -e ".[dev]"
	cd $(BACKEND) && .venv/bin/pre-commit install

format:
	cd $(BACKEND) && .venv/bin/ruff format .

lint:
	cd $(BACKEND) && .venv/bin/ruff check .

typecheck:
	cd $(BACKEND) && .venv/bin/mypy .

test:
	cd $(BACKEND) && .venv/bin/pytest

arch:
	cd $(BACKEND) && .venv/bin/lint-imports

coverage:
	cd $(BACKEND) && .venv/bin/pytest \
		--cov --cov-report=term-missing --cov-report=html

ui:
	cd frontend && npm run dev

check: clean format lint typecheck test coverage arch

check-run: check serve

serve:
	cd $(BACKEND) && .venv/bin/uvicorn src.infraestrutura.aplicacao_web:iniciar_aplicacao --factory --reload --host 127.0.0.1 --port 8080

run:
	cd $(BACKEND) && .venv/bin/uvicorn src.infraestrutura.aplicacao_web:iniciar_aplicacao --factory --host $(BOOKMARK_HOST) --port 8080

run-api-only:
	cd $(BACKEND) && UI_ENABLED=false .venv/bin/uvicorn src.infraestrutura.aplicacao_web:iniciar_aplicacao --factory --host $(BOOKMARK_HOST) --port 8080

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache"   -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache"   -exec rm -rf {} + 2>/dev/null || true
	rm -rf $(BACKEND)/htmlcov $(BACKEND)/.coverage
