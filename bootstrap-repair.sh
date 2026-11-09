#!/usr/bin/env bash

set -Eeuo pipefail

ROOT_DIR="$(pwd)"

echo
echo "========================================"
echo " Bookmark Manager Bootstrap Repair"
echo "========================================"
echo

########################################
# Helpers
########################################

info() {
  echo "[INFO] $1"
}

ok() {
  echo "[ OK ] $1"
}

warn() {
  echo "[WARN] $1"
}

fail() {
  echo "[FAIL] $1"
  exit 1
}

########################################
# Validacoes de ambiente
########################################

command -v node >/dev/null \
  || fail "Node.js nao encontrado"

command -v npm >/dev/null \
  || fail "npm nao encontrado"

command -v git >/dev/null \
  || fail "git nao encontrado"

command -v make >/dev/null \
  || fail "make nao encontrado"

ok "Ferramentas basicas encontradas"

########################################
# Estrutura obrigatoria
########################################

mkdir -p \
backend \
frontend \
docs/adr \
docs/risks \
docs/test-plan \
backend/tests \
frontend/tests

ok "Estrutura validada"

########################################
# Git
########################################

if [ ! -d ".git" ]; then
  git init
  ok "Repositorio Git criado"
else
  ok "Repositorio Git ja existe"
fi

########################################
# README
########################################

if [ ! -f README.md ]; then
cat > README.md <<'README'
# Bookmark Manager

Gerenciador local de favoritos.

## Stack

- React
- Vite
- Node.js
- Express
- SQLite

## Comandos

make run
make test
README

ok "README criado"
else
  ok "README preservado"
fi

########################################
# ADR inicial
########################################

if [ ! -f docs/adr/0001-initial-stack.md ]; then

cat > docs/adr/0001-initial-stack.md <<'ADR'
# ADR-0001

## Decisão

Usar:

- React
- Vite
- Node.js
- Express
- SQLite

## Motivo

Aplicação local.
Offline.
Privacidade.

## Consequências

Positivas:
- simples
- portátil

Negativas:
- SQLite possui limitações de concorrência
ADR

ok "ADR criada"
else
  ok "ADR preservada"
fi

########################################
# Makefile
########################################

cat > Makefile <<'MAKEFILE'
.PHONY: help frontend backend run test clean

help:
	@echo "Comandos disponíveis:"
	@echo "make run"
	@echo "make backend"
	@echo "make frontend"
	@echo "make test"
	@echo "make clean"

frontend:
	cd frontend && npm run dev

backend:
	cd backend && npm run dev

run:
	bash -c '(cd backend && npm run dev) & (cd frontend && npm run dev)'

test:
	cd backend && npm test
	cd frontend && npm test

clean:
	find . -name node_modules -type d -prune -exec rm -rf {} +
	find . -name package-lock.json -delete
MAKEFILE

ok "Makefile atualizado"

########################################
# package.json backend
########################################

if [ -f backend/package.json ]; then

node <<'NODE'
const fs=require('fs')

const pkgPath='backend/package.json'
const pkg=JSON.parse(fs.readFileSync(pkgPath,'utf8'))

pkg.scripts=pkg.scripts||{}

if(!pkg.scripts.test){
  pkg.scripts.test='vitest'
}

fs.writeFileSync(
  pkgPath,
  JSON.stringify(pkg,null,2)
)
NODE

ok "backend/package.json validado"

else
  warn "backend/package.json nao encontrado"
fi

########################################
# package.json frontend
########################################

if [ -f frontend/package.json ]; then

node <<'NODE'
const fs=require('fs')

const pkgPath='frontend/package.json'
const pkg=JSON.parse(fs.readFileSync(pkgPath,'utf8'))

pkg.scripts=pkg.scripts||{}

if(!pkg.scripts.test){
  pkg.scripts.test='vitest'
}

fs.writeFileSync(
  pkgPath,
  JSON.stringify(pkg,null,2)
)
NODE

ok "frontend/package.json validado"

else
  warn "frontend/package.json nao encontrado"
fi

########################################
# Validacao final
########################################

echo
echo "========================================"
echo "CHECK FINAL"
echo "========================================"

[ -f Makefile ] \
  && ok "Makefile"

[ -d docs ] \
  && ok "Docs"

[ -d backend ] \
  && ok "Backend"

[ -d frontend ] \
  && ok "Frontend"

echo
echo "Projeto validado."
echo
echo "Proximos comandos:"
echo
echo "make help"
echo "make run"
echo "make test"
echo
