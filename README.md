# 🔖 Bookmark Manager

**Gerenciador pessoal de favoritos com funcionamento local e offline.**

O Bookmark Manager é uma aplicação pessoal desenvolvida para importar, armazenar, organizar e pesquisar favoritos exportados de navegadores, oferecendo uma experiência centralizada de gerenciamento sem depender de serviços externos.

O projeto prioriza privacidade, funcionamento offline, integridade dos arquivos originais e organização inteligente dos favoritos.

---

## 📌 1. Objetivos do Projeto

- **Funcionamento offline:** utilização da aplicação sem dependência de conexão com a internet.
- **Privacidade:** todos os dados dos favoritos devem permanecer localmente, sem envio para serviços externos.
- **Multiplataforma:** compatibilidade com Windows, Linux e macOS.
- **Preservação dos arquivos originais:** importação sem modificar ou sobrescrever os arquivos HTML exportados.
- **Prevenção de duplicidades:** identificação de favoritos já importados e prevenção de registros duplicados.
- **Organização:** gerenciamento de favoritos por categorias, pastas e agrupamentos.
- **Pesquisa:** localização rápida de favoritos armazenados.
- **Armazenamento local:** persistência dos dados utilizando SQLite.

---

## 🏗️ 2. Arquitetura e Stack Tecnológica

O projeto utiliza uma arquitetura separada entre frontend e backend, com comunicação por API local.

### 2.1. Frontend

| Tecnologia | Finalidade                          |
| ---------- | ----------------------------------- |
| React      | Construção da interface             |
| Vite       | Ambiente de desenvolvimento e build |
| Vitest     | Testes automatizados do frontend    |

### 2.2. Backend

| Tecnologia | Finalidade                         |
| ---------- | ---------------------------------- |
| Python     | Linguagem principal                |
| FastAPI    | Construção da API                  |
| SQLAlchemy | Mapeamento objeto-relacional (ORM) |
| SQLite     | Banco de dados local               |
| Pytest     | Testes automatizados do backend    |
| Ruff       | Lint                               |
| Mypy       | Checagem estática de tipos         |

### 2.3. Processamento de Arquivos

| Tecnologia    | Finalidade                                                |
| ------------- | --------------------------------------------------------- |
| BeautifulSoup | Interpretação e extração de informações dos arquivos HTML |

---

## 📂 3. Estrutura do Projeto

bookmark-manager/
│
├── backend/
│ ├── app/
│ │ ├── api/ # Routers FastAPI (health, filesystem, bookmarks)
│ │ ├── database/ # Modelos ORM (SQLAlchemy) — sem engine por enquanto
│ │ ├── schemas/ # DTOs Pydantic
│ │ ├── services/
│ │ │ ├── busca_arquivos/ # Motor de varredura de diretórios
│ │ │ ├── bookmark_parser.py # Parser de HTML exportado
│ │ │ └── filesystem_service.py
│ │ ├── config.py # Configuração via variáveis de ambiente
│ │ └── main.py # Entrypoint FastAPI
│ │
│ ├── tests/ # Testes automatizados (pytest)
│ ├── pyproject.toml # Config unificada: ruff, mypy, pytest, coverage
│ ├── requirements.txt
│ └── requirements-dev.txt
│
├── frontend/
│ ├── src/ # Código-fonte da interface
│ ├── tests/ # Testes automatizados (vitest)
│ ├── package.json
│ └── vite.config.js # Configurado com proxy → backend
│
├── docs/
│ ├── adr/ # Architecture Decision Records
│ ├── checklists/
│ ├── risks/
│ └── test-plan/
│
├── .github/workflows/ci.yml # CI: ruff + mypy + pytest + vitest + eslint
├── Makefile # Atalhos (make help para listar)
└── README.md

text

---

## ⚙️ 4. Ambiente de Desenvolvimento

### 4.1. Pré-requisitos

- Python 3.12+
- Node.js 22+ e npm
- Make
- Git

### 4.2. Configuração do Backend

Da raiz do projeto:
make install

text

Cria `backend/.venv` (se não existir) e instala `requirements-dev.txt`.

### 4.3. Configuração do Frontend

cd frontend
npm install

text

---

## ▶️ 5. Execução e Comandos

Todos os comandos devem ser executados **na raiz do projeto**. Rode `make` (ou `make help`) para listar.

### 5.1. Verificação do Ambiente

make doctor

text

Verifica Python, Node, npm, Make e presença do `.venv`.

### 5.2. Qualidade (lint + typecheck + testes)

make check # ruff + mypy + pytest (rápido, ~1s)
make lint # apenas ruff
make typecheck # apenas mypy
make test # apenas pytest (backend)
make test-frontend # apenas vitest
make test-all # backend + frontend
make coverage # pytest --cov + HTML em backend/htmlcov/

text

### 5.3. Executar o Backend

make serve

text

A API fica disponível em:

- **API:** <http://127.0.0.1:8000>
- **Documentação Swagger:** <http://127.0.0.1:8000/docs>
- **OpenAPI JSON:** <http://127.0.0.1:8000/openapi.json>

### 5.4. Executar o Frontend

make ui

text

O Vite serve em <http://localhost:5173>. Requisições para `/api/*` são proxiadas para `http://127.0.0.1:8000` — **CORS não entra em jogo em desenvolvimento**.

### 5.5. Variáveis de Ambiente

Copie `backend/.env.example` para `backend/.env` (não versionado) e ajuste conforme necessário:

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `APP_NAME` | `Bookmark Manager` | Nome exposto nos metadados da API |
| `APP_ENV` | `dev` | Ambiente (`dev`, `prod`) |
| `DATABASE_URL` | `sqlite:///./bookmarks.db` | Conexão SQLite (ainda não usada — ver ADR-0003) |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Origens permitidas para CORS (separadas por vírgula) |
| `MAX_UPLOAD_BYTES` | `10485760` (10 MB) | Limite de upload de arquivo |

---

## 🧪 6. Convenções de Desenvolvimento

### 6.1. Docstrings

Todos os módulos Python devem possuir uma docstring de módulo, descrevendo sua responsabilidade. Formato: Google Style (validado por `ruff` via `convention = "google"`).

**Exemplo:**

```python
"""Parser de favoritos exportados de navegadores."""
6.2. Funções Públicas
Todas as funções públicas devem possuir docstrings explicando sua finalidade, parâmetros e retorno.

Exemplo:

python
def parse_bookmarks(html_content: str) -> list[BookmarkImportado]:
    """Extrai favoritos de um HTML exportado.

    Args:
        html_content: Conteúdo bruto do arquivo HTML.

    Returns:
        Lista de favoritos encontrados.
    """
🔒 7. Diretrizes de Privacidade e Segurança
A privacidade é um requisito fundamental da arquitetura do Bookmark Manager.

Os favoritos devem ser armazenados exclusivamente no ambiente local.

Nenhum dado dos favoritos deve ser enviado para serviços externos.

A aplicação deve funcionar sem dependência de APIs externas ou serviços em nuvem.

Os arquivos HTML originais devem permanecer intactos.

A importação deve ser autorizada pelo usuário e limitada aos arquivos permitidos.

A aplicação deve evitar duplicações durante importações recorrentes.

O acesso aos arquivos deve respeitar as permissões do sistema operacional.

📊 8. Status do Desenvolvimento
8.1. Concluído
Estrutura inicial do projeto.

Backend FastAPI com routers registrados (health, filesystem, bookmarks).

Frontend com React + Vite + proxy de dev para a API.

Modelos ORM definidos (SQLAlchemy) — schema-alvo, sem engine/conexão ainda.

Parser de favoritos HTML corrigido e testado (incluindo pastas aninhadas).

Endpoint POST /api/bookmarks/import funcional (parse + retorno JSON, sem persistência).

90 testes no backend, 92% de cobertura; ruff + mypy verdes.

CI no GitHub Actions (backend + frontend).

CORS configurável, limite de upload, testes de contrato OpenAPI.

8.2. Em Desenvolvimento / Próximas Etapas
Persistência dos favoritos em SQLite (engine + repositories + migrations).

Fluxo de importação com armazenamento (hoje só parse + retorno).

Identificação e tratamento de duplicidades entre imports.

Integração end-to-end: UI envia HTML, backend persiste, UI lista favoritos salvos.

🗺️ 9. Evolução do Projeto
O desenvolvimento segue uma evolução incremental, priorizando a confiabilidade da importação e a integridade dos dados antes da expansão das funcionalidades de organização e gerenciamento.

As próximas evoluções contemplam:

Organização automática por categorias.

Sugestões inteligentes de agrupamento.

Pesquisa e filtragem de favoritos.

Gerenciamento de favoritos e pastas.

Experiência de utilização via navegador e aplicação desktop.

Ampliação da cobertura de testes automatizados.

📄 10. Licença e Finalidade
Uso pessoal e educacional.

O Bookmark Manager é um projeto de desenvolvimento pessoal, sem finalidade comercial definida.

text

**Principais correções:**

| Antes | Depois |
|---|---|
| `backend/main.py` na estrutura | `backend/app/main.py` |
| `make doctor`, `make api`, `make ui`, `make test-*` (não existiam) | **novos targets no Makefile** (ver abaixo) |
| "SQLite configurado" | "schema ORM definido; **sem engine** ainda" |
| "make api" | "make serve" |
| Sem menção a proxy/CORS | seção 5.4 e 5.5 documentando ambos |
| Sem env vars documentadas | tabela completa com defaults |

---

# 7i.1 — `Makefile` (addendum)

Pra o README não mentir, adicionar 4 targets ao Makefile:

```makefile
# adicionar após o target `serve`, antes do `clean`:

ui:
 cd frontend && npm run dev

test-frontend:
 cd frontend && npm test

test-all: test test-frontend

doctor:
    @echo "Python:  $$(python3 --version 2>&1 || echo '❌ faltando')"
    @echo "Node:    $$(node --version 2>&1 || echo '❌ faltando')"
    @echo "npm:     $$(npm --version 2>&1 || echo '❌ faltando')"
    @echo "make:    $$(make --version 2>&1 | head -1 || echo '❌ faltando')"
    @test -d $(VENV) && echo "venv:    ✅ $(VENV)" || echo "venv:    ❌ rode 'make install'"
