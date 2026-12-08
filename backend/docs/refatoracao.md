# Refatoração do backend: bookmark-manager

Atualizado em 08/12/2026. Atualizar a cada mudança.

## 1. Critério

O `app/` é organizado a partir do `main.py`: cada funcionalidade registrada nele tem um lugar. O que nenhuma delas usa sai do código (o histórico fica no Git).

## 2. Estrutura

```text
app/
├── main.py              monta a aplicação e registra as rotas
├── configuracao.py      variáveis de ambiente
├── saude.py             GET /health
├── arquivos/
│   ├── rotas.py         GET /api/filesystem/folders e /files
│   └── exploracao.py    leitura do disco
└── favoritos/
    ├── rotas.py         POST /api/bookmarks/import (só HTTP)
    ├── esquemas.py      formato do JSON
    ├── importacao.py    validações do arquivo
    └── leitor.py        HTML para favoritos
```

Regra de dependência: `main` → `rotas` → lógica. A lógica não importa FastAPI.

## 3. O que saiu

| Removido | Motivo |
| --- | --- |
| Motor de busca (`busca_arquivos`: busca, modelos, constantes) | A rota só precisa listar os `.html` de uma pasta |
| Filtros, `ConteudoExtraido`, `DestinoDeArquivo`, `formatar_*` | Sem uso pela aplicação |
| `database/models.py` | Persistência ainda não existe |
| `APP_NAME`, `APP_ENV`, `DATABASE_URL` | Lidas e nunca usadas |
| Testes do código removido e `conftest.py` | Sem alvo |

Recuperar um arquivo antigo: `git show 0c2316f:backend/app/database/models.py`.

## 4. Contrato preservado

URLs, parâmetro `path`, campo `file`, campos do JSON, códigos de erro e variáveis `CORS_ORIGINS` e `MAX_UPLOAD_BYTES`.

**Uma diferença:** o código antigo também escondia arquivos com o atributo "oculto" do Windows. O novo considera oculto apenas o nome iniciado por ponto.

## 5. Verificação (cópia, Python 3.13)

- Testes, `ruff check` e `mypy .` limpos
- Listagem antiga e nova comparadas sobre a mesma árvore de arquivos, com resultado igual
- Servidor iniciado e respondendo em `/health`, `/import` e `/files`
- Cobertura menor em número de testes que os 90 anteriores porque o código removido levou os seus

Pendente: executar na máquina local (Python 3.14.4) e no CI (3.12).

## 6. Lições

| Problema | Causa | Prevenção |
| --- | --- | --- |
| `app/` pela metade, com código duplicado | Troca manual de vários arquivos, com o novo colado abaixo do antigo | Trocar a pasta inteira, ou um arquivo por commit com `Ctrl+A` antes de colar |
| `mypy` cego ou com módulo duplicado | `backend.app` e `backend/__init__.py` | Uma só raiz de import |
| Teste que não falhava | `is not None` sobre lista | Comparar com o valor esperado |

## 7. Próximos passos (teste vermelho primeiro)

1. Restringir a exploração a uma pasta raiz permitida. Hoje qualquer caminho é listado. Até lá, servidor só em `127.0.0.1`.
2. Tratar falta de permissão em `/folders`.
3. Aceitar `.htm` também na listagem.
4. Alinhar a versão do Python local e do CI.
5. Decidir sobre `sqlalchemy` em `requirements.txt`, hoje sem uso.
