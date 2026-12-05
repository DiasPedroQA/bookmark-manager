# 🔖 Bookmark Manager

**Gerenciador pessoal de favoritos com funcionamento local e offline.**

O Bookmark Manager é uma aplicação pessoal desenvolvida para importar, armazenar, organizar e pesquisar favoritos exportados de navegadores, oferecendo uma experiência centralizada de gerenciamento sem depender de serviços externos.

O projeto prioriza privacidade, funcionamento offline, integridade dos arquivos originais e organização inteligente dos favoritos.

---

## 📌 1. Objetivos do Projeto

- **Funcionamento offline:** utilização da aplicação sem dependência de conexão com a internet.
- **Privacidade:** todos os dados dos favoritos devem permanecer localmente, sem envio para serviços externos.
- **Multiplataforma:** compatibilidade com Windows, Linux e macOS.
- **Preservação dos arquivos originais:** importação sem modificar ou sobrescrever os arquivos HTML exportados.
- **Prevenção de duplicidades:** identificação de favoritos já importados e prevenção de registros duplicados.
- **Organização:** gerenciamento de favoritos por categorias, pastas e agrupamentos.
- **Pesquisa:** localização rápida de favoritos armazenados.
- **Armazenamento local:** persistência dos dados utilizando SQLite.

---

## 🏗️ 2. Arquitetura e Stack Tecnológica

O projeto utiliza uma arquitetura separada entre frontend e backend, com comunicação por API local.

### 2.1. Frontend

| Tecnologia | Finalidade                          |
| ---------- | ----------------------------------- |
| React      | Construção da interface             |
| Vite       | Ambiente de desenvolvimento e build |
| Vitest     | Testes automatizados do frontend    |

### 2.2. Backend

| Tecnologia | Finalidade                         |
| ---------- | ---------------------------------- |
| Python     | Linguagem principal                |
| FastAPI    | Construção da API                  |
| SQLAlchemy | Mapeamento objeto-relacional (ORM) |
| SQLite     | Banco de dados local               |
| Pytest     | Testes automatizados do backend    |

### 2.3. Processamento de Arquivos

| Tecnologia    | Finalidade                                                |
| ------------- | --------------------------------------------------------- |
| BeautifulSoup | Interpretação e extração de informações dos arquivos HTML |

---

## 📂 3. Estrutura do Projeto

```
bookmark-manager/
│
├── backend/
│   ├── app/
│   │   ├── api/              # Endpoints e rotas da API
│   │   ├── database/         # Configuração e acesso ao banco
│   │   └── services/         # Regras de negócio e processamento
│   │
│   ├── tests/                # Testes automatizados do backend
│   ├── main.py               # Inicialização da API
│   └── requirements.txt      # Dependências Python
│
├── frontend/
│   ├── src/                  # Código-fonte da interface
│   ├── tests/                # Testes automatizados do frontend
│   └── package.json          # Dependências e scripts
│
├── docs/                     # Documentação do projeto
│
├── Makefile                  # Atalhos para comandos de desenvolvimento
└── README.md                 # Documentação principal
```

---

## ⚙️ 4. Ambiente de Desenvolvimento

### 4.1. Pré-requisitos

- Python 3
- Node.js e npm
- Make
- Git

### 4.2. Configuração do Backend

Acesse a pasta do backend:

```
cd backend
```

Crie o ambiente virtual:

```
python3 -m venv .venv
```

Ative o ambiente virtual:

**Linux / macOS:**

```
source .venv/bin/activate
```

Instale as dependências:

```
pip install -r requirements.txt
```

### 4.3. Configuração do Frontend

Acesse a pasta do frontend:

```
cd frontend
```

Instale as dependências:

```
npm install
```

---

## ▶️ 5. Execução e Comandos

Os comandos abaixo devem ser executados na raiz do projeto.

### 5.1. Verificação do Ambiente

```
make doctor
```

Verifica as condições básicas do ambiente de desenvolvimento.

### 5.2. Executar o Backend

```
make api
```

A API ficará disponível em:

- **API:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Documentação Swagger:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 5.3. Executar o Frontend

```
make ui
```

### 5.4. Executar os Testes

| Comando              | Descrição                     |
| -------------------- | ----------------------------- |
| `make test-backend`  | Executa os testes do backend  |
| `make test-frontend` | Executa os testes do frontend |
| `make test`          | Executa todos os testes       |

---

## 🧪 6. Convenções de Desenvolvimento

### 6.1. Docstrings

Todos os módulos Python devem possuir uma docstring de módulo, descrevendo sua responsabilidade.

**Exemplo:**

```
"""
Bookmark parser services.

Contém funções responsáveis pela interpretação
de favoritos exportados por navegadores.
"""
```

### 6.2. Funções Públicas

Todas as funções públicas devem possuir docstrings explicando sua finalidade, parâmetros e retorno.

**Exemplo:**

```
def parse_bookmarks(html_content: str) -> list:
    """
    Extrai favoritos de um HTML exportado.

    Args:
        html_content:
            Conteúdo bruto do HTML.

    Returns:
        Lista de favoritos encontrados.
    """
```

---

## 🔒 7. Diretrizes de Privacidade e Segurança

A privacidade é um requisito fundamental da arquitetura do Bookmark Manager.

- Os favoritos devem ser armazenados exclusivamente no ambiente local.
- Nenhum dado dos favoritos deve ser enviado para serviços externos.
- A aplicação deve funcionar sem dependência de APIs externas ou serviços em nuvem.
- Os arquivos HTML originais devem permanecer intactos.
- A importação deve ser autorizada pelo usuário e limitada aos arquivos permitidos.
- A aplicação deve evitar duplicações durante importações recorrentes.
- O acesso aos arquivos deve respeitar as permissões do sistema operacional.

---

## 📊 8. Status do Desenvolvimento

### 8.1. Concluído

- Estrutura inicial do projeto.
- Backend com FastAPI.
- Frontend com React e Vite.
- Banco de dados SQLite configurado.
- Ambiente inicial de testes.
- Primeiros testes do parser de favoritos.

### 8.2. Em Desenvolvimento

- Parser completo de favoritos HTML.
- Persistência dos favoritos no SQLite.
- Fluxo de importação de bookmarks.
- Identificação e tratamento de duplicidades.

---

## 🗺️ 9. Evolução do Projeto

O desenvolvimento seguirá uma evolução incremental, priorizando a confiabilidade da importação e a integridade dos dados antes da expansão das funcionalidades de organização e gerenciamento.

As próximas evoluções contemplam:

- Organização automática por categorias.
- Sugestões inteligentes de agrupamento.
- Pesquisa e filtragem de favoritos.
- Gerenciamento de favoritos e pastas.
- Experiência de utilização via navegador e aplicação desktop.
- Ampliação da cobertura de testes automatizados.

---

## 📄 10. Licença e Finalidade

**Uso pessoal e educacional.**

O Bookmark Manager é um projeto de desenvolvimento pessoal, sem finalidade comercial definida.
