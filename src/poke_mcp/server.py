"""FastMCP server instance, lifespan, and shared HTTP client."""

from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Logging (always stderr — stdout is reserved for JSON-RPC)
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stderr)],
)

logger = logging.getLogger("poke_mcp")

# ---------------------------------------------------------------------------
# Shared HTTP client
# ---------------------------------------------------------------------------

BASE_URL = "https://pokeapi.co/api/v2"

api_client: httpx.AsyncClient | None = None


async def fetch(endpoint: str) -> dict[str, Any] | None:
    """GET a PokeAPI endpoint using the shared client.

    Returns parsed JSON on success, ``None`` on any error.
    """
    if api_client is None:
        logger.error("HTTP client not initialised")
        return None

    url = f"/{endpoint}" if not endpoint.startswith("/") else endpoint
    try:
        resp = await api_client.get(url)
        resp.raise_for_status()
        return resp.json()
    except httpx.TimeoutException:
        logger.warning("Timeout: %s", url)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            logger.info("Not found: %s", url)
        else:
            logger.error("HTTP %s: %s", exc.response.status_code, url)
    except httpx.RequestError as exc:
        logger.error("Request error: %s — %s", url, exc)
    return None


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(server: FastMCP):  # noqa: ARG001
    """Create and tear down the shared httpx client."""
    global api_client  # noqa: PLW0603

    api_client = httpx.AsyncClient(
        base_url=BASE_URL,
        timeout=30.0,
        headers={"User-Agent": "poke-mcp/0.1.0"},
        limits=httpx.Limits(max_connections=20, max_keepalive_connections=5),
    )
    logger.info("HTTP client ready (%s)", BASE_URL)

    try:
        yield
    finally:
        await api_client.aclose()
        api_client = None
        logger.info("HTTP client closed")


# ---------------------------------------------------------------------------
# FastMCP instance — tools are registered in tools.py
# ---------------------------------------------------------------------------

mcp = FastMCP("pokeapi", lifespan=lifespan)

# Import tools so they register on `mcp`
import poke_mcp.tools  # noqa: F401, E402


def main() -> None:
    """Entry point for the MCP server (stdio transport)."""
    if sys.stdin.isatty():
        print(
            "\n"
            "  poke-mcp is an MCP server and cannot be run directly.\n"
            "  It should be launched automatically by Claude Desktop.\n"
            "\n"
            "  If you haven't installed yet, run install.exe first.\n"
        )
        try:
            input("  Press Enter to close...")
        except EOFError:
            pass
        sys.exit(1)
    mcp.run(transport="stdio")
