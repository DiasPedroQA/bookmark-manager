# ADR-0003: Composição por container e estado da aplicação

## Status

Aceito.

## Contexto

A fase piloto precisa conectar o endpoint REST ao use case sem fazer com que
`adapters` importe `infrastructure` diretamente.

## Decisão

O container concreto é criado em `infrastructure/di/container.py`. A fábrica
publica o container em `app.state.container`. O adaptador REST obtém o use case
a partir da requisição, sem import top-level de infraestrutura.

## Consequências

- O contrato de importação permanece verde.
- Testes podem sobrescrever a dependência do use case.
- O container é o único local que instancia `PathlibFileSystemAdapter`.
