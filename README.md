# poke-mcp

MCP server that exposes [PokeAPI v2](https://pokeapi.co/api/v2/) as tools for AI agents.
Works with Claude Desktop, Cursor, Windsurf, Claude Code CLI, and any MCP-compatible client.

**[Documentation](https://rsilvagit.github.io/poke-mcp)** · **[Releases](https://github.com/rsilvagit/poke-mcp/releases)**

## Quick Start (Windows .exe)

1. Download `install.exe` from the [Releases](https://github.com/rsilvagit/poke-mcp/releases) page
2. Run `install.exe` — select your IDEs and it configures them automatically
3. Restart your IDEs — the tools will appear in the tools menu

Supported IDEs: **Claude Desktop**, **Cursor**, **Windsurf**, **Claude Code CLI**

No Python installation required. To uninstall, run `install.exe` again and choose Uninstall.

### Manual setup

Add to your IDE's MCP config file:

```json
{
  "mcpServers": {
    "pokeapi": {
      "command": "C:\\path\\to\\poke-mcp.exe"
    }
  }
}
```

| IDE | Config Path |
|-----|------------|
| Claude Desktop | `%APPDATA%\Claude\claude_desktop_config.json` |
| Cursor | `%APPDATA%\Cursor\User\globalStorage\cursor.mcp\mcp.json` |
| Windsurf | `%APPDATA%\Codeium\windsurf\mcp_config.json` |
| Claude Code CLI | `%USERPROFILE%\.claude.json` |

## Available Tools

| Tool | Description |
|------|-------------|
| `get_pokemon` | Stats, types, abilities, sprites |
| `get_pokemon_species` | Flavor text, habitat, evolution chain, egg groups |
| `list_pokemon` | Paginated Pokemon listing |
| `get_evolution_chain` | Full evolution tree with trigger details |
| `get_type` | Type damage relations (2x, 0.5x, 0x) |
| `get_move` | Move power, accuracy, PP, effects |
| `get_ability` | Ability description and Pokemon list |
| `get_item` | Item cost, category, effects |
| `get_pokemon_encounters` | Wild encounter locations |
| `get_berry` | Berry growth, flavors, natural gift |

## Project Structure

```
src/poke_mcp/
  __init__.py        # Package version
  __main__.py        # Entry point (python -m poke_mcp)
  server.py          # FastMCP instance, lifespan, shared httpx client
  tools.py           # 10 PokeAPI tools
tests/
  test_tools.py      # Unit tests with mocked API
build.py             # PyInstaller build (server + installer)
install.py           # Windows installer with visual UI
```

## Development

### Requirements

- Python 3.11+

### Setup

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows
# source .venv/bin/activate   # Linux/Mac
pip install -e ".[dev]"
```

### Run from source

```bash
python -m poke_mcp
```

### Test and lint

```bash
pytest
ruff check src/ tests/
ruff format src/ tests/
```

### Build executables

```bash
python build.py
# Output: dist/poke-mcp.exe  (MCP server)
#         dist/install.exe    (self-contained installer)
```

## License

MIT
