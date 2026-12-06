# ADR-0002

## Status

Aceito. Substitui o backend Node/Express de [ADR-0001](0001-initial-stack.md).

## Decisão

Backend oficial passa a ser Python/FastAPI.

## Frontend

React

## Backend

FastAPI

## Banco

SQLite (ainda não conectado — ver [ADR-0003](0003-refatoracao-caminho-3.md))

## Motivo

Familiaridade com Python, tipagem estática via `mypy`, ecossistema de parsing
(`BeautifulSoup`) consolidado, deploy local simples e boa ergonomia com FastAPI.
