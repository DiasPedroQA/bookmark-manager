# Arquitetura do backend

## Fluxo de dependências

`dominio <- aplicacao <- adaptadores <- infraestrutura`

- `dominio`: entidades, value objects, portas e exceções. Somente `stdlib`.
- `aplicacao`: casos de uso e DTOs puros.
- `adaptadores`: REST Pydantic e UI.
- `infraestrutura`: configuração, filesystem, banco, composição e servidor.

## Regras

1. A UI chama casos de uso via container, não via HTTP.
2. A sandbox do filesystem pertence ao value object de domínio.
3. Pydantic permanece em schemas dos adaptadores e settings de infraestrutura.
4. Adaptadores não importam infraestrutura diretamente.
5. Infraestrutura não importa `adaptadores/api` nem `adaptadores/interface_usuario`.

## Estrutura vertical

A condensação mantém uma estrutura por camada e um módulo por feature:

```text
backend/src/
├── dominio/
│   ├── arquivos.py
│   └── favoritos.py
├── aplicacao/
│   ├── arquivos.py
│   └── favoritos.py
├── adaptadores/
│   ├── api.py
│   └── interface_usuario.py
└── infraestrutura/
    ├── configuracoes.py
    ├── composicao.py
    ├── arquivos.py
    ├── registros.py
    └── aplicacao_web.py
```

Cada módulo concentra os DTOs, entidades e casos de uso relacionados. A espelhagem
repetida de diretórios foi substituída por testes enxutos em `backend/tests/`:

```text
tests/
├── simulacoes.py
├── test_dominio.py
├── test_aplicacao.py
├── test_api.py
├── test_infraestrutura.py
└── test_arquitetura.py
```

## Entrypoint

O backend oficial é criado por `src/infraestrutura/aplicacao_web.py`.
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
- Fakes em `infraestrutura`.
- Pydantic em `dominio`.

## Riscos aceitos

- **Troca de symlink durante a listagem (TOCTOU):** entre a checagem de contenção e o
  `os.scandir`, outro processo local poderia trocar a pasta por um symlink externo.
  Aceito porque o servidor escuta em `127.0.0.1` por padrão (`BOOKMARK_HOST`) e o app é
  de uso pessoal: quem consegue explorar isso já tem acesso à máquina. Revisitar antes
  de expor o app na rede.
- **Upload pela interface NiceGUI:** o limite de tamanho é aplicado no navegador
  (`max_file_size`); a API REST lê em blocos e responde 413 ao passar do limite.
