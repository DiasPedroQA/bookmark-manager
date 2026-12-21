BOOKMARK_HOST ?= 127.0.0.1

# Makefile do Bookmark Manager.
#
# Uso: `make` (ou `make help`) lista os alvos.

.DEFAULT_GOAL := help

BACKEND := backend
VENV    := $(BACKEND)/.venv
PIP     := $(VENV)/bin/pip

.PHONY: help install format lint typecheck test test-frontend test-all coverage \
        check check-run serve ui run run-api-only arch clean doctor \
        setup quality tests test-cycle run-cycle full

# ============================================================
# Ajuda
# ============================================================
help:
	@echo "Alvos disponíveis:"
	@echo ""
	@echo "  Ambiente:"
	@echo "    install         Cria/atualiza o .venv do backend"
	@echo "    setup           Alias para install"
	@echo "    doctor          Verifica pré-requisitos do ambiente"
	@echo "    clean           Remove caches e artefatos"
	@echo ""
	@echo "  Qualidade (granular):"
	@echo "    format          Formata o backend (ruff format)"
	@echo "    lint            ruff check em todo o backend"
	@echo "    typecheck       mypy em todo o backend"
	@echo "    arch            Contratos de importação (lint-imports)"
	@echo ""
	@echo "  Qualidade (agrupado):"
	@echo "    quality         format + lint + typecheck"
	@echo ""
	@echo "  Testes (granular):"
	@echo "    test            pytest (rápido)"
	@echo "    coverage        pytest --cov + HTML em backend/htmlcov/"
	@echo "    test-frontend   vitest (frontend)"
	@echo ""
	@echo "  Testes (agrupado):"
	@echo "    tests           test + coverage + arch"
	@echo "    test-all        test + test-frontend"
	@echo "    test-cycle      Alias para test-all"
	@echo ""
	@echo "  Ciclo completo:"
	@echo "    check           clean + quality + tests"
	@echo "    check-run       check + serve"
	@echo "    run-cycle       Alias para check-run"
	@echo "    full            Alias para check-run"
	@echo ""
	@echo "  Execução:"
	@echo "    serve           uvicorn com reload em :8080"
	@echo "    run             uvicorn em :8080 (host=$(BOOKMARK_HOST))"
	@echo "    run-api-only    uvicorn sem UI"
	@echo "    ui              vite dev server em :5173"

# ============================================================
# Ambiente
# ============================================================
install:
	cd $(BACKEND) && python3 -m venv .venv
	cd $(BACKEND) && .venv/bin/pip install --upgrade pip
	cd $(BACKEND) && .venv/bin/pip install -e ".[dev]"
	cd $(BACKEND) && .venv/bin/pre-commit install

setup: install
	@echo "✅ Ambiente pronto."

doctor:
	@echo "Python: $$(python3 --version 2>&1)"
	@echo "Node:   $$(node --version 2>&1 || echo 'ausente')"
	@echo "npm:    $$(npm --version 2>&1 || echo 'ausente')"
	@echo "Venv:   $$([ -d $(VENV) ] && echo 'ok' || echo 'ausente')"

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache"   -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache"   -exec rm -rf {} + 2>/dev/null || true
	rm -rf $(BACKEND)/htmlcov $(BACKEND)/.coverage

# ============================================================
# Qualidade (granular)
# ============================================================
format:
	cd $(BACKEND) && .venv/bin/ruff format .

lint:
	cd $(BACKEND) && .venv/bin/ruff check .

typecheck:
	cd $(BACKEND) && .venv/bin/mypy .

arch:
	cd $(BACKEND) && .venv/bin/lint-imports

# ============================================================
# Testes (granular)
# ============================================================
test:
	cd $(BACKEND) && .venv/bin/pytest

coverage:
	cd $(BACKEND) && .venv/bin/pytest \
		--cov --cov-report=term-missing --cov-report=html

test-frontend:
	cd frontend && npm test

# ============================================================
# Agrupamentos — Qualidade
# ============================================================
quality: format lint typecheck
	@echo "✅ Qualidade ok."

# ============================================================
# Agrupamentos — Testes
# ============================================================
tests: test coverage arch
	@echo "✅ Testes backend ok."

test-all: test test-frontend

test-cycle: test-all
	@echo "✅ Backend + Frontend ok."

# ============================================================
# Agrupamentos — Ciclo completo
# ============================================================
check: clean quality tests
	@echo "✅ Check completo."

check-run: check serve

run-cycle: check-run
	@echo "✅ Ciclo completo executado."

full: check-run

# ============================================================
# Execução
# ============================================================
serve:
	cd $(BACKEND) && .venv/bin/uvicorn src.infraestrutura.aplicacao_web:iniciar_aplicacao --factory --reload --host 127.0.0.1 --port 8080

run:
	cd $(BACKEND) && .venv/bin/uvicorn src.infraestrutura.aplicacao_web:iniciar_aplicacao --factory --host $(BOOKMARK_HOST) --port 8080

run-api-only:
	cd $(BACKEND) && UI_ENABLED=false .venv/bin/uvicorn src.infraestrutura.aplicacao_web:iniciar_aplicacao --factory --host $(BOOKMARK_HOST) --port 8080

ui:
	cd frontend && npm run dev
