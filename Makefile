.PHONY: help frontend backend dev test clean run

help:
	@echo "Comandos disponíveis:"
	@echo "make frontend"
	@echo "make backend"
	@echo "make run"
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
