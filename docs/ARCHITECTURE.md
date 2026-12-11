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

Cada feature deve permanecer separada em `arquivos` e `favoritos` dentro das quatro
camadas. Testes devem espelhar essa organização em `tests/application`,
`tests/domain`, `tests/adapters` e `tests/infrastructure`.

## Entrypoint

O backend oficial é criado por `src/infrastructure/web/app_factory.py`.
Os endpoints existentes são:

- `/healthz` e `/readyz`;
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
