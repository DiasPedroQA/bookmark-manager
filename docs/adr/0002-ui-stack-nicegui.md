# ADR-0002: UI com NiceGUI

## Status

Aceito.

## Contexto

A aplicação deve entregar web app e API REST a partir do mesmo processo Python.

## Decisão

Usar NiceGUI sobre FastAPI. O modo é controlado por `UI_ENABLED`. Quando falso,
somente a API é montada. Quando verdadeiro, API e UI são iniciadas no mesmo processo.
A UI chama casos de uso diretamente por DI, nunca por loopback HTTP.

Fallback para FastAPI + Jinja2 + HTMX será considerado somente se NiceGUI não puder
ser instalado.
