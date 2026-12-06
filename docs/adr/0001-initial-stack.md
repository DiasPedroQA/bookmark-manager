# ADR-0001

## Status

**Superseded por [ADR-0002](0002-python-backend.md)** quanto ao backend (Node/Express → Python/FastAPI).
A decisão sobre SQLite continua válida.

## Decisão original

Usar:

- React
- Vite
- Node.js
- Express
- SQLite

## Motivo

Aplicação local. Offline. Portável.

## Consequências

Positivas:

- simples
- rápida evolução

Negativas:

- SQLite possui limitações de concorrência
