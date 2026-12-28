# Makefile do Bookmark Manager.
#
# Uso: `make` (ou `make help`) lista os alvos.

.DEFAULT_GOAL := help
PASTA ?= $(CURDIR)
BIN := .venv/bin

.PHONY: help install run test check format

help:
	@echo "make install | run PASTA=/caminho | test | check | format"

install:
	cd backend && python3 -m venv .venv && $(BIN)/pip install -e ".[dev]" && $(BIN)/pre-commit install

run:
	cd backend && PASTA_RAIZ="$(PASTA)" $(BIN)/uvicorn src.infraestrutura.aplicacao_web:criar_aplicacao --factory --reload --host 127.0.0.1 --port 8080

test:
	cd backend && $(BIN)/pytest --cov

check:
	cd backend && $(BIN)/ruff check . && $(BIN)/ruff format --check . && $(BIN)/mypy src tests && $(BIN)/lint-imports && $(BIN)/pytest --cov

format:
	cd backend && $(BIN)/ruff check --fix . && $(BIN)/ruff format .
