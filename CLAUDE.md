# poke-mcp

MCP (Model Context Protocol) server for PokeAPI v2 integration.

## Project Overview

This project provides an MCP server that exposes PokeAPI v2 (https://pokeapi.co/api/v2/) as tools for LLM agents. It allows AI assistants to query Pokemon data through structured tool calls.

## Tech Stack

- **Language**: Python 3.14
- **MCP SDK**: `mcp[cli]` (FastMCP with stdio transport)
- **HTTP Client**: httpx (async)
- **API**: PokeAPI v2 (no auth required, no rate limits)

## Project Structure

- `server.py` - MCP server with all 10 tools
- `pyproject.toml` - Project config and dependencies

## Setup

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install "mcp[cli]" httpx   # Windows
# or: source .venv/bin/activate && pip install "mcp[cli]" httpx  # Linux/Mac
```

## Running

```bash
.venv/Scripts/python.exe server.py   # starts stdio MCP server
```

## MCP Tools Available

| Tool | Description |
|------|-------------|
| `get_pokemon` | Pokemon stats, types, abilities, sprites |
| `get_pokemon_species` | Flavor text, habitat, evolution chain, egg groups |
| `list_pokemon` | Paginated Pokemon listing |
| `get_evolution_chain` | Full evolution tree |
| `get_type` | Type damage relations |
| `get_move` | Move power, accuracy, effects |
| `get_ability` | Ability description and Pokemon list |
| `get_item` | Item cost, category, effects |
| `get_pokemon_encounters` | Wild encounter locations |
| `get_berry` | Berry growth, flavors, natural gift |

## Custom Commands

- `/pokeapi <request>` - Invokes the PokeAPI specialist agent for API integration tasks

## Conventions

- Use async/await for all HTTP calls
- Cache API responses where possible
- Use type hints throughout
- Keep MCP tools focused and single-purpose
- Names in PokeAPI are always lowercase with hyphens (e.g., `mega-punch`, `thunder-stone`)
- Tool outputs return formatted text (not raw JSON) for LLM readability
