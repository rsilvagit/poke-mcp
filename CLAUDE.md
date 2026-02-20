# poke-mcp

MCP server that exposes PokeAPI v2 as tools for AI agents.

## Tech Stack

- **Python** 3.11+
- **MCP SDK**: `mcp>=1.2.0` (FastMCP, stdio transport)
- **HTTP**: httpx (async, single shared client via lifespan)
- **API**: PokeAPI v2 — no auth, no rate limits

## Project Structure

```
src/poke_mcp/
  __init__.py        # Package version
  __main__.py        # Entry point (python -m poke_mcp)
  server.py          # FastMCP instance, lifespan, shared httpx client
  tools.py           # 10 PokeAPI tools
tests/
  test_tools.py      # Unit tests with mocked API responses
build.py             # PyInstaller build script
install.py           # Windows installer with visual UI
```

## Commands

```bash
pip install -e ".[dev]"          # Install in editable mode
python -m poke_mcp               # Run MCP server (stdio)
pytest                            # Run tests
ruff check src/ tests/            # Lint
ruff format src/ tests/           # Format
python build.py                   # Build .exe (server + installer)
```

## Tools

| Tool | Description |
|------|-------------|
| `get_pokemon` | Stats, types, abilities, sprites |
| `get_pokemon_species` | Flavor text, habitat, evolution, egg groups |
| `list_pokemon` | Paginated listing |
| `get_evolution_chain` | Full evolution tree |
| `get_type` | Damage relations |
| `get_move` | Power, accuracy, PP, effects |
| `get_ability` | Description + Pokemon list |
| `get_item` | Cost, category, effects |
| `get_pokemon_encounters` | Wild encounter locations |
| `get_berry` | Growth, flavors, natural gift |

## Custom Slash Commands

- `/pokeapi <request>` — PokeAPI specialist agent

## Conventions

- Logging always to stderr (stdout = JSON-RPC)
- Single shared `httpx.AsyncClient` via `lifespan()` — never create per-request
- Tool outputs return formatted text, not raw JSON
- PokeAPI names are lowercase with hyphens (e.g. `thunder-stone`)
- Type hints on all functions
