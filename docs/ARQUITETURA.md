# Arquitetura do backend

## Fluxo de dependências

`domain <- application <- adapters <- infrastructure`

- `domain`: entidades, value objects, portas e exceções. Somente `stdlib`.
- `application`: casos de uso e DTOs puros.
- `adapters`: REST Pydantic e UI.
- `infrastructure`: configuração, filesystem, banco, composição e servidor.

## Regras

1. A UI chama casos de uso via container, não via HTTP.
2. A sandbox do filesystem pertence ao value object de domínio.
3. Pydantic permanece em schemas dos adaptadores e settings de infraestrutura.
4. Adaptadores não importam infraestrutura diretamente.
5. Infraestrutura não importa `adapters/api` nem `adapters/ui`.

## Estrutura vertical

A condensação mantém uma estrutura por camada e um módulo por feature:

```text
backend/src/
├── domain/
│   ├── arquivos.py
│   └── favoritos.py
├── application/
│   ├── arquivos.py
│   └── favoritos.py
├── adapters/
│   ├── api.py
│   └── ui.py
└── infrastructure/
    ├── config.py
    ├── container.py
    ├── filesystem.py
    ├── logging.py
    └── web.py
```

Cada módulo concentra os DTOs, entidades e casos de uso relacionados. A espelhagem
repetida de diretórios foi substituída por testes enxutos em `backend/tests/`:

```text
tests/
├── fakes.py
├── test_domain.py
├── test_application.py
├── test_api.py
├── test_infrastructure.py
└── test_architecture.py
```

## Entrypoint

O backend oficial é criado por `src/infrastructure/web/app_factory.py`.
Os endpoints existentes são:

- `/backend_ok` e `/frontend_ok`;
- `/api/v1/arquivos`;
- `/api/bookmarks/import`.
- `/api/bookmarks/export`.

O diretório `backend/app/` não faz mais parte da aplicação.

## Anti-padrões

- Use case importando FastAPI, NiceGUI ou `pathlib`.
- Entidade com `pathlib.Path`.
- Lógica de negócio em routers.
- Fakes em `infrastructure`.
- Pydantic em `domain`.
