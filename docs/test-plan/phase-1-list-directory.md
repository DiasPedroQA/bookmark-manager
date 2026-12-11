# Plano de teste — Fase 1

## Unitários puros

- Normalização e rejeição de caminhos perigosos no `Path`.
- Imutabilidade e igualdade/hash.
- Validações das entidades.
- Ordenação de diretórios antes de arquivos.
- Caso vazio, não encontrado e caminho que é arquivo.

## Integração filesystem

- Conteúdo real em `tmp_path`.
- Arquivo inexistente e caminho que não é diretório.
- Symlink interno listado com metadado correto.
- Symlink externo rejeitado em `stat` e omitido em `list_dir`.

## API

- Root e subdiretório retornam 200.
- Caminho ausente retorna 404.
- Traversal retorna 400 sem stack trace.
- Arquivo usado como diretório retorna 400.
