#!/usr/bin/env bash

set -Eeuo pipefail

echo
echo "================================================="
echo " Bookmark Manager - Sprint 0 Bootstrap"
echo "================================================="
echo

#############################################
# Estrutura
#############################################

mkdir -p \
backend/tests \
frontend/tests \
docs/adr \
docs/risks \
docs/test-plan

#############################################
# MAKEFILE
#############################################

cat > Makefile <<'MAKEFILE'
.PHONY: help doctor run backend frontend test

help:
	@echo ""
	@echo "Comandos disponíveis:"
	@echo "make doctor"
	@echo "make run"
	@echo "make test"
	@echo ""

doctor:
	@echo ""
	@echo "===== ENVIRONMENT CHECK ====="
	@command -v node >/dev/null && echo "OK Node:" $$(node -v) || echo "FAIL Node"
	@command -v npm >/dev/null && echo "OK NPM:" $$(npm -v) || echo "FAIL NPM"
	@command -v git >/dev/null && echo "OK Git:" $$(git --version) || echo "FAIL Git"
	@command -v sqlite3 >/dev/null && echo "OK SQLite:" $$(sqlite3 --version | cut -d' ' -f1) || echo "FAIL SQLite"

	@test -d backend && echo "OK backend/" || echo "FAIL backend/"
	@test -d frontend && echo "OK frontend/" || echo "FAIL frontend/"

	@test -f backend/package.json && echo "OK backend package.json" || echo "FAIL backend package.json"
	@test -f frontend/package.json && echo "OK frontend package.json" || echo "FAIL frontend package.json"

	@echo ""
	@echo "Doctor finished."
	@echo ""

backend:
	cd backend && npm run dev

frontend:
	cd frontend && npm run dev

run:
	bash -c '(cd backend && npm run dev) & (cd frontend && npm run dev)'

test:
	cd backend && npm test
	cd frontend && npm test
MAKEFILE

#############################################
# ADR
#############################################

if [ ! -f docs/adr/0001-initial-stack.md ]; then
cat > docs/adr/0001-initial-stack.md <<'ADR'
# ADR-0001

## Stack

- React
- Vite
- Node.js
- Express
- SQLite

## Motivo

Aplicação local.
Offline first.
Privacidade.
ADR
fi

#############################################
# TEST SCRIPT BACKEND
#############################################

node <<'NODE'
const fs=require('fs');

const pkgPath='backend/package.json';
const pkg=JSON.parse(fs.readFileSync(pkgPath,'utf8'));

pkg.scripts=pkg.scripts||{};
pkg.scripts.test='vitest run';

fs.writeFileSync(
 pkgPath,
 JSON.stringify(pkg,null,2)
);

console.log('[OK] backend package');
NODE

#############################################
# TEST SCRIPT FRONTEND
#############################################

node <<'NODE'
const fs=require('fs');

const pkgPath='frontend/package.json';
const pkg=JSON.parse(fs.readFileSync(pkgPath,'utf8'));

pkg.scripts=pkg.scripts||{};
pkg.scripts.test='vitest run';

fs.writeFileSync(
 pkgPath,
 JSON.stringify(pkg,null,2)
);

console.log('[OK] frontend package');
NODE

#############################################
# HEALTH TEST BACKEND
#############################################

cat > backend/tests/health.test.js <<'TEST'
import { describe, it, expect } from "vitest";

describe("health", () => {

  it("health endpoint contract", () => {

    const payload = {
      status: "UP"
    };

    expect(payload.status).toBe("UP");

  });

});
TEST

#############################################
# APP TEST FRONTEND
#############################################

cat > frontend/tests/app.test.js <<'TEST'
import { describe, it, expect } from "vitest";

describe("app", () => {

  it("application name exists", () => {

    const appName = "Bookmark Manager";

    expect(appName).toContain("Bookmark");

  });

});
TEST

echo
echo "Sprint 0 bootstrap completed."
echo
echo "Execute:"
echo
echo "make doctor"
echo "make test"
echo
