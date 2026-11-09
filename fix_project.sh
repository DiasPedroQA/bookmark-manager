#!/usr/bin/env bash

set -e

echo "=================================="
echo "Bookmark Manager Repair"
echo "=================================="

mkdir -p \
backend/tests \
frontend/tests \
docs/adr \
docs/test-plan \
docs/risks

echo "[OK] Estrutura criada"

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

echo "[OK] Makefile criado"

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
make clean
README

echo "[OK] README criado"

node <<'NODE'
const fs=require('fs');

const files=[
'backend/package.json',
'frontend/package.json'
];

for(const file of files){
  const pkg=JSON.parse(fs.readFileSync(file,'utf8'));

  pkg.scripts=pkg.scripts||{};
  pkg.scripts.test='vitest';

  fs.writeFileSync(
    file,
    JSON.stringify(pkg,null,2)
  );
}

console.log('[OK] Scripts de teste adicionados');
NODE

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
Portável.

## Consequências

Positivas:

- simples
- rápida evolução

Negativas:

- SQLite possui limitações de concorrência
ADR

echo "[OK] ADR criada"

git add .

echo
echo "=================================="
echo "REPARO FINALIZADO"
echo "=================================="
echo
echo "Próximos comandos:"
echo
echo "make run"
echo "make test"
echo
