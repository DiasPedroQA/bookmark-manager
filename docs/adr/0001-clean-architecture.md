# ADR-0001: Clean Architecture

## Status

Aceito.

## Contexto

O backend precisa suportar API REST e interface web a partir do mesmo código-fonte,
mantendo regras de negócio independentes de FastAPI, NiceGUI e persistência.

## Decisão

Adotar camadas `domain`, `application`, `adapters` e `infrastructure`, com slices
verticais `arquivos` e `favoritos`. A composição depende de portas e ocorre em
`infrastructure/di` ou fábrica da aplicação.

## Consequências

- O domínio usa somente `stdlib`.
- Casos de uso dependem de portas e DTOs puros.
- Adaptadores não acessam infraestrutura diretamente.
- Regras podem ser testadas sem disco ou rede.
