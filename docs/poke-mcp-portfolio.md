# PokeAPI MCP Server — Documentacao de Portfolio

> MCP server que expoe a PokeAPI v2 como ferramentas para agentes de IA. Construido com Python, FastMCP e httpx.

**Repositorio:** [github.com/rsilvagit/poke-mcp](https://github.com/rsilvagit/poke-mcp)
**Documentacao online:** [rsilvagit.github.io/poke-mcp](https://rsilvagit.github.io/poke-mcp)
**Release:** [v2.0.0](https://github.com/rsilvagit/poke-mcp/releases/tag/v2.0.0)

---

## 1. Visao Geral

O **poke-mcp** e um servidor MCP (Model Context Protocol) que permite que agentes de IA — como Claude Desktop, Cursor, Windsurf e Claude Code CLI — consultem dados de Pokemon diretamente da PokeAPI v2 atraves de 10 ferramentas especializadas.

### O que e MCP?

O Model Context Protocol (MCP) e um protocolo aberto criado pela Anthropic que padroniza a comunicacao entre aplicacoes de IA e fontes de dados externas. Funciona como um "USB-C para IA" — uma interface universal que conecta modelos de linguagem a ferramentas e APIs.

### Por que este projeto?

- **Demonstrar dominio do protocolo MCP** — padrao emergente para integracao de IA com ferramentas externas
- **Arquitetura async moderna** — uso de httpx com connection pooling e lifespan management
- **Deploy cross-IDE** — instalador automatizado com deteccao de 4 IDEs diferentes
- **Distribuicao standalone** — empacotamento com PyInstaller para .exe sem dependencias

---

## 2. Arquitetura

### Diagrama de Componentes

```
+-------------------+       stdio (JSON-RPC)       +------------------+
|                   | <---------------------------> |                  |
|   Claude Desktop  |                               |   poke-mcp       |
|   Cursor          |                               |   (FastMCP)      |
|   Windsurf        |                               |                  |
|   Claude Code     |                               +--------+---------+
|                   |                                        |
+-------------------+                                        | httpx (async)
                                                             |
                                                    +--------v---------+
                                                    |                  |
                                                    |   PokeAPI v2     |
                                                    |  pokeapi.co      |
                                                    |                  |
                                                    +------------------+
```

### Transporte: stdio

O servidor usa transporte **stdio** (stdin/stdout) com JSON-RPC 2.0. Isso significa:

- **stdout** e exclusivo para mensagens JSON-RPC — nunca pode ter logs ou prints
- **stderr** e usado para logging estruturado
- A IDE lanca o processo do servidor e se comunica via pipes

### Camadas

| Camada | Arquivo | Responsabilidade |
|--------|---------|------------------|
| Entry Point | `__main__.py` | Bootstrap — `python -m poke_mcp` |
| Server | `server.py` | FastMCP instance, lifespan, httpx client compartilhado, funcao `fetch()` |
| Tools | `tools.py` | 10 ferramentas MCP registradas via decorator `@mcp.tool()` |
| Installer | `install.py` | Instalador multi-IDE com UI visual no terminal |
| Build | `build.py` | Empacotamento PyInstaller (server + installer) |
| Tests | `test_tools.py` | Testes unitarios com mock de respostas HTTP |

---

## 3. Padroes e Decisoes de Design

### 3.1 Singleton HTTP Client via Lifespan

**Problema:** Criar um `httpx.AsyncClient` por request desperdicaria conexoes e seria ineficiente.

**Solucao:** Um unico client compartilhado, criado no `lifespan()` do FastMCP e injetado como variavel global do modulo.

```python
@asynccontextmanager
async def lifespan(server: FastMCP):
    global api_client
    api_client = httpx.AsyncClient(
        base_url=BASE_URL,
        timeout=30.0,
        limits=httpx.Limits(max_connections=20, max_keepalive_connections=5),
    )
    try:
        yield
    finally:
        await api_client.aclose()
```

**Por que essa abordagem:**
- Connection pooling automatico (ate 20 conexoes, 5 keep-alive)
- Cleanup garantido no shutdown via `finally`
- Base URL centralizada — tools nao precisam conhecer a URL completa
- Timeout configurado uma unica vez

### 3.2 Funcao `fetch()` como Gateway Unico

Todas as tools passam por uma unica funcao `fetch()` que encapsula:

- Montagem de URL relativa
- Tratamento granular de erros (timeout, 404, outros HTTP errors, erros de conexao)
- Retorno `None` em qualquer erro — simplifica o fluxo nas tools

```python
async def fetch(endpoint: str) -> dict[str, Any] | None:
```

**Beneficio:** Nenhuma tool precisa fazer try/except ou tratar HTTP. O contrato e simples: recebeu `None`? Retorna mensagem "not found".

### 3.3 Tools como Formatadores de Texto

Cada tool segue o mesmo padrao:

1. Chama `fetch()` com o endpoint
2. Se `None`, retorna mensagem de erro amigavel
3. Extrai campos do JSON com safe navigation (`.get()`, `or {}`)
4. Retorna texto formatado em Markdown

**Decisao importante:** Tools retornam **texto formatado**, nao JSON bruto. Isso porque:
- O LLM consome texto melhor que JSON gigante
- Reduz tokens consumidos na resposta
- O usuario vê informacao legivel se inspecionar

### 3.4 Registry Pattern no Instalador

O instalador usa um **registry de IDEs** com dataclass:

```python
@dataclass
class IDETarget:
    name: str
    config_path_fn: Callable[[], Path]
    detect_fn: Callable[[], bool]
```

**Beneficios:**
- Adicionar uma nova IDE = adicionar 1 entrada no array `IDE_TARGETS`
- Logica de configure/unconfigure e generica — funciona para qualquer IDE
- Deteccao automatica baseada na existencia do diretorio de config

### 3.5 Decorator-Based Tool Registration

As tools sao registradas no FastMCP usando o decorator `@mcp.tool()`:

```python
@mcp.tool()
async def get_pokemon(name_or_id: str) -> str:
    """Get Pokemon details including stats, types, abilities, and sprites."""
```

O **docstring** serve duplo proposito:
- Documentacao Python padrao
- **Descricao da tool** que o LLM ve ao decidir qual ferramenta usar

O **type hint** dos parametros gera automaticamente o JSON Schema que o LLM usa para chamar a tool.

---

## 4. Ferramentas Disponiveis

### Pokemon
| Tool | Endpoint | Dados Retornados |
|------|----------|-----------------|
| `get_pokemon` | `/pokemon/{id}` | Stats base, tipos, abilities, sprites, peso, altura |
| `get_pokemon_species` | `/pokemon-species/{id}` | Flavor text, habitat, egg groups, evolution chain ID, tags (legendary/mythical) |
| `list_pokemon` | `/pokemon?limit&offset` | Listagem paginada com controle de limite (1-100) |
| `get_pokemon_encounters` | `/pokemon/{id}/encounters` | Locais de captura por versao, metodo, chance e nivel |

### Batalha
| Tool | Endpoint | Dados Retornados |
|------|----------|-----------------|
| `get_type` | `/type/{id}` | Relacoes de dano completas (2x, 0.5x, 0x) em ataque e defesa |
| `get_move` | `/move/{id}` | Poder, precisao, PP, classe, efeito, meta (ailment, drain, crit) |
| `get_ability` | `/ability/{id}` | Descricao, efeito completo, lista de Pokemon (ate 30) |

### Itens e Berries
| Tool | Endpoint | Dados Retornados |
|------|----------|-----------------|
| `get_item` | `/item/{id}` | Custo, categoria, efeitos, atributos, Pokemon que seguram |
| `get_berry` | `/berry/{id}` | Crescimento, sabores, firmeza, Natural Gift (tipo + poder) |

### Evolucao
| Tool | Endpoint | Dados Retornados |
|------|----------|-----------------|
| `get_evolution_chain` | `/evolution-chain/{id}` | Arvore completa com triggers (level-up, item, happiness, trade) |

---

## 5. Testes

### Estrategia

- **Mock no nivel do httpx.AsyncClient** — o client real nunca e chamado
- **Fixture `autouse`** injeta o mock em `server.api_client` antes de cada teste
- **Helper `_mock_response()`** cria respostas HTTP mockadas com status configuravel

### Cobertura

| Tool | Cenarios Testados |
|------|-------------------|
| `get_pokemon` | Sucesso (Pikachu completo), Not Found (404) |
| `get_type` | Sucesso (Electric com relacoes de dano) |
| `list_pokemon` | Sucesso (paginacao), Clamp de limite (999 -> 100) |
| `get_evolution_chain` | Arvore completa (Pichu -> Pikachu -> Raichu) |
| `get_move` | Sucesso (Thunderbolt com efeito e meta) |
| `get_item` | Sucesso (Master Ball) |
| `get_berry` | Sucesso (Cheri Berry com sabores) |
| `get_pokemon_species` | Sucesso (Pikachu com flavor text e evolution chain) |

### Execucao

```bash
pytest                    # Roda todos os testes
pytest -v                 # Verbose com nomes dos testes
pytest --tb=short         # Traceback resumido
```

---

## 6. Instalador Multi-IDE

### IDEs Suportadas

| IDE | Config Path | Deteccao |
|-----|------------|----------|
| Claude Desktop | `%APPDATA%/Claude/claude_desktop_config.json` | Diretorio `Claude` existe |
| Cursor | `%APPDATA%/Cursor/User/globalStorage/cursor.mcp/mcp.json` | Diretorio `Cursor` existe |
| Windsurf | `%APPDATA%/Codeium/windsurf/mcp_config.json` | Diretorio `Codeium/windsurf` existe |
| Claude Code CLI | `%USERPROFILE%/.claude.json` | Diretorio `.claude` existe |

### Fluxo

1. **Banner** com informacoes do instalador
2. **Deteccao automatica** de IDEs instaladas
3. **Menu com checkboxes** — IDEs detectadas vem pre-selecionadas
4. **Toggle interativo** — usuario digita numeros para alternar
5. **Instalacao**: copia .exe para `%LOCALAPPDATA%/poke-mcp/` e configura cada IDE selecionada
6. **Desinstalacao**: remove entrada de todas as IDEs e deleta o diretorio

### Design Visual

O instalador usa **ANSI escape codes** para cores no terminal Windows:
- `[OK]` verde para sucesso
- `[FAIL]` vermelho para erros
- `>>>` cyan para prompts
- `[!]` amarelo para avisos

---

## 7. Build e Distribuicao

### PyInstaller

O `build.py` gera dois executaveis:

1. **`poke-mcp.exe`** — servidor MCP standalone (~30MB)
   - `--onefile`: arquivo unico com todas as dependencias
   - `--collect-all=mcp`: coleta todos os assets do SDK MCP
   - Hidden imports para httpx, anyio, pydantic, uvicorn, etc.

2. **`install.exe`** — instalador self-contained (~30MB)
   - Embute o `poke-mcp.exe` via `--add-data`
   - O usuario so precisa baixar e executar este arquivo

### Pipeline de Release

```
python build.py                          # Gera dist/poke-mcp.exe e dist/install.exe
git tag v2.0.0 && git push --tags       # Tag de versao
gh release create v2.0.0 ...            # Release no GitHub
gh release upload v2.0.0 dist/*.exe     # Upload dos assets
```

---

## 8. Stack Tecnica

| Tecnologia | Versao | Papel |
|-----------|--------|-------|
| Python | 3.11+ | Runtime |
| MCP SDK | >=1.2.0 | Framework MCP (FastMCP, stdio) |
| httpx | >=0.27.0 | Cliente HTTP async |
| PyInstaller | >=6.0 | Empacotamento .exe |
| pytest | >=8.0 | Framework de testes |
| pytest-asyncio | >=0.23 | Suporte async nos testes |
| ruff | >=0.6.0 | Linter + formatter |
| hatchling | - | Build backend (pyproject.toml) |

---

## 9. Estrutura do Repositorio

```
poke-mcp/
|-- src/
|   |-- poke_mcp/
|       |-- __init__.py        # Versao do pacote
|       |-- __main__.py        # Entry point (python -m poke_mcp)
|       |-- server.py          # FastMCP, lifespan, httpx client, fetch()
|       |-- tools.py           # 10 tools registradas via @mcp.tool()
|-- tests/
|   |-- test_tools.py          # Testes unitarios com mock HTTP
|-- docs/
|   |-- index.html             # Pagina de documentacao (GitHub Pages)
|   |-- poke-mcp-portfolio.md  # Este documento (Obsidian)
|-- build.py                   # Script PyInstaller
|-- install.py                 # Instalador multi-IDE
|-- pyproject.toml             # Configuracao do projeto, deps, ruff, pytest
|-- CLAUDE.md                  # Instrucoes para agentes de IA
|-- README.md                  # Documentacao do repositorio
```

---

## 10. Convencoes

- **Logging sempre em stderr** — stdout e reservado para JSON-RPC
- **Client HTTP unico** via lifespan — nunca criar por request
- **Outputs em texto formatado** — nao JSON bruto
- **Nomes da PokeAPI em lowercase com hifens** — ex: `thunder-stone`, `fire-punch`
- **Type hints em todas as funcoes**
- **Ruff** como linter e formatter unico (substitui black + isort + flake8)

---

## 11. Competencias Demonstradas

- **Protocolos de IA**: MCP (Model Context Protocol) com transporte stdio
- **Python Async**: asynccontextmanager, httpx async, connection pooling
- **Design Patterns**: Singleton (HTTP client), Registry (IDE targets), Gateway (fetch)
- **Empacotamento**: PyInstaller one-file com hidden imports e embedded data
- **Testes**: Mock de clientes HTTP async, fixtures com autouse, cobertura por tool
- **UX de Terminal**: ANSI colors, menus interativos, deteccao automatica
- **DevOps**: GitHub Releases, versionamento semantico, distribuicao standalone
- **Documentacao**: README tecnico, documentacao de portfolio, pagina web
