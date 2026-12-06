# Pre Feature-001

## Infra

- [x] Git
- [x] FastAPI
- [x] Vite
- [ ] SQLite (schema definido; engine/persistência adiada — ver ADR-0003)
- [x] Python venv (`backend/.venv`)
- [x] Make (targets `check`, `coverage`, `serve`, `ui`, `doctor`)

## Testes

- [x] Pytest passando (90 testes, 92% cobertura)
- [x] Vitest passando
- [x] Ruff limpo
- [x] Mypy limpo
- [x] CI no GitHub Actions (backend + frontend)

## APIs

- [x] `GET /` (root)
- [x] `GET /health`
- [x] `GET /docs` (Swagger)
- [x] `GET /api/filesystem/folders`
- [x] `GET /api/filesystem/files`
- [x] `POST /api/bookmarks/import`
- [x] Contrato OpenAPI testado

## Banco

- [x] Models definidos (`app/database/models.py`)
- [ ] Criação automática do banco (adiado — ver ADR-0003)

## Parser

- [x] BeautifulSoup
- [x] Testes de parser (9 testes; cobre pastas aninhadas, top-level, duplicatas)

## Hardening (Caminho 3)

- [x] CORS configurável (`CORS_ORIGINS`)
- [x] Limite de upload (`MAX_UPLOAD_BYTES`)
- [x] Testes de contrato OpenAPI
- [x] `pyproject.toml` consolidado (pytest + coverage)
- [x] Proxy Vite → backend (`/api/*`)
