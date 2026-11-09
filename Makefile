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

clean:
	rm -rf coverage
	rm -rf dist