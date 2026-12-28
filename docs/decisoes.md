# Decisões do projeto

| Decisão | Motivo |
| --- | --- |
| Camadas (domínio, aplicação, adaptadores, infraestrutura) | Testar as regras sem disco nem servidor |
| Um só processo serve API e tela, em `127.0.0.1` | Um comando para subir e nada exposto na rede |
| Tela em HTML e JavaScript puros | Sem etapa de build |
| Importação escolhendo o arquivo na tela | Simples e aproveitável no celular |
| Busca sem termo traz só os favoritos | Regra do produto |
| Nenhum HTML de favoritos no Git | O repositório é público |
| Cobertura mínima que só sobe, até 92% | Não perder o que já está testado |
