# ADR-0003

## Título

Refatoração estrutural do backend (Caminho 3)

## Status

Aceito

## Contexto

O backend cresceu com inconsistências estruturais: código duplicado entre
`formatacao.py` e `modelos.py`, imports frágeis dependentes de `sys.path`,
routers escritos mas não registrados no `main.py`, `/health` duplicado entre
`main.py` e `api/health.py`, parser de bookmarks com bugs em pastas aninhadas
(duplicação) e links de nível raiz descartados, além de vazamento de tipos do
`bs4` para o domínio.

## Decisão

Refatoração em 6 PRs cirúrgicos, sem novas features:

1. **Registrar routers** e mover `backend/main.py` → `backend/app/main.py`.
2. **Eliminar duplicação** entre `formatacao.py` e `modelos.py` — apenas `formatacao.py` normaliza.
3. **`filesystem_service.list_html_files` delega** ao motor `busca_arquivos`.
4. **Remover pastas-fantasma** (`repositories/`, `models/`, `connection.py`) e consolidar `.gitignore`.
5. **Corrigir `bookmark_parser`** — dataclass `BookmarkImportado`, percurso por ancestrais para pastas aninhadas, top-level preservado.
6. **Endpoint `POST /api/bookmarks/import`** funcional, sem persistência.

Hardening adicional (Caminho 3):

- CORS configurável via `CORS_ORIGINS`.
- Limite de upload via `MAX_UPLOAD_BYTES`.
- Testes de contrato OpenAPI.
- `pytest.ini` consolidado em `pyproject.toml`.

## Consequências

Positivas:

- 90 testes automatizados, 92% de cobertura.
- `make check` (ruff + mypy + pytest) roda em ~1s.
- Endpoint de import funcional de ponta a ponta.
- Parser correto para estruturas aninhadas.

Negativas / dívidas conscientes:

- **Sem persistência**: `database/models.py` só tem schema, sem engine. Decisão adiada.
- **Sem deduplicação** de URLs entre imports.
- **CORS em dev** pode ser simplificado pelo proxy do Vite; CORS fica para prod.

## Quando reabrir

- Se surgir requisito concreto de consulta ("listar importados", "deduplicar entre imports", "histórico"), **implementar persistência** seguindo o schema atual.
- Se CORS virar dor em dev, ativar proxy do Vite (já configurado).

## Referências

- `backend/app/main.py`
- `backend/app/services/bookmark_parser.py`
- `backend/app/api/bookmarks.py`
- `docs/adr/0002-python-backend.md`
