# Gerenciador de Favoritos

App pessoal, local e offline, para reunir favoritos exportados de navegadores.

## Situação atual

- **Funciona:** importar um HTML de favoritos (até 10 MB) e ver a lista; buscar arquivos numa pasta.
- **Ainda não:** salvar (a lista some ao recarregar), evitar duplicados e exportar.

## Como usar

Requer Python 3.11 ou mais novo, `make` e Linux ou macOS.

| Comando | O que faz |
| --- | --- |
| `make install` | Cria o ambiente e liga as verificações de commit |
| `make run PASTA=/caminho` | Abre em http://127.0.0.1:8080 |
| `make test` | Roda os testes e mede a cobertura |
| `make check` | Todas as verificações (rode antes do commit) |
| `make format` | Corrige estilo e formatação |

## Pastas

- `backend/src/dominio`: regras, sem disco nem web
- `backend/src/aplicacao`: casos de uso
- `backend/src/adaptadores`: rotas HTTP
- `backend/src/infraestrutura`: disco e servidor
- `backend/tests`: testes
- `frontend`: tela em HTML e JavaScript

Decisões em [docs/decisoes.md](docs/decisoes.md).
