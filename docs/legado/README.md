# Código legado

O diretório `backend/app/` foi a implementação anterior do backend. A migração
para `backend/src/` preserva o contrato público `/api/bookmarks/import` e
expõe os endpoints novos em `/api/v1/arquivos`.

Este diretório registra que o código legado não faz mais parte do entrypoint
oficial e deve ser consultado apenas para comparação histórica.
