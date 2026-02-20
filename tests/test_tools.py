"""Tests for PokeAPI MCP tools."""

from __future__ import annotations

from unittest.mock import AsyncMock

import httpx
import pytest

import poke_mcp.server as server
from poke_mcp.tools import (
    get_berry,
    get_evolution_chain,
    get_item,
    get_move,
    get_pokemon,
    get_pokemon_species,
    get_type,
    list_pokemon,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

PIKACHU_DATA = {
    "id": 25,
    "name": "pikachu",
    "base_experience": 112,
    "height": 4,
    "weight": 60,
    "types": [{"slot": 1, "type": {"name": "electric", "url": ""}}],
    "abilities": [
        {"ability": {"name": "static", "url": ""}, "is_hidden": False, "slot": 1},
        {"ability": {"name": "lightning-rod", "url": ""}, "is_hidden": True, "slot": 3},
    ],
    "stats": [
        {"base_stat": 35, "effort": 0, "stat": {"name": "hp", "url": ""}},
        {"base_stat": 55, "effort": 0, "stat": {"name": "attack", "url": ""}},
        {"base_stat": 40, "effort": 0, "stat": {"name": "defense", "url": ""}},
        {"base_stat": 50, "effort": 0, "stat": {"name": "special-attack", "url": ""}},
        {"base_stat": 50, "effort": 0, "stat": {"name": "special-defense", "url": ""}},
        {"base_stat": 90, "effort": 2, "stat": {"name": "speed", "url": ""}},
    ],
    "sprites": {
        "front_default": "https://example.com/25.png",
        "other": {"official-artwork": {"front_default": "https://example.com/art/25.png"}},
    },
}

ELECTRIC_TYPE_DATA = {
    "id": 13,
    "name": "electric",
    "damage_relations": {
        "double_damage_to": [{"name": "water", "url": ""}, {"name": "flying", "url": ""}],
        "half_damage_to": [{"name": "grass", "url": ""}, {"name": "electric", "url": ""}],
        "no_damage_to": [{"name": "ground", "url": ""}],
        "double_damage_from": [{"name": "ground", "url": ""}],
        "half_damage_from": [{"name": "flying", "url": ""}, {"name": "electric", "url": ""}],
        "no_damage_from": [],
    },
}

POKEMON_LIST_DATA = {
    "count": 1350,
    "next": "https://pokeapi.co/api/v2/pokemon?offset=5&limit=5",
    "previous": None,
    "results": [
        {"name": "bulbasaur", "url": ""},
        {"name": "ivysaur", "url": ""},
        {"name": "venusaur", "url": ""},
        {"name": "charmander", "url": ""},
        {"name": "charmeleon", "url": ""},
    ],
}


@pytest.fixture(autouse=True)
def _mock_client():
    """Inject a mock httpx.AsyncClient into server.api_client for all tests."""
    mock = AsyncMock(spec=httpx.AsyncClient)
    server.api_client = mock
    yield mock
    server.api_client = None


def _mock_response(json_data: dict | list | None, status: int = 200):
    """Create a mock httpx.Response."""
    resp = AsyncMock(spec=httpx.Response)
    resp.status_code = status
    resp.json.return_value = json_data
    if status >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            message=f"HTTP {status}",
            request=AsyncMock(),
            response=resp,
        )
    else:
        resp.raise_for_status.return_value = None
    return resp


# ---------------------------------------------------------------------------
# get_pokemon
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_pokemon_success(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(PIKACHU_DATA)

    result = await get_pokemon("pikachu")

    assert "# Pikachu (#25)" in result
    assert "Type: Electric" in result
    assert "HP: 35" in result
    assert "Speed: 90" in result
    assert "Total: 320" in result
    assert "Static" in result
    assert "Lightning Rod (hidden)" in result


@pytest.mark.asyncio
async def test_get_pokemon_not_found(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(None, status=404)

    result = await get_pokemon("fakemon")

    assert "not found" in result.lower()


# ---------------------------------------------------------------------------
# get_type
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_type_success(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(ELECTRIC_TYPE_DATA)

    result = await get_type("electric")

    assert "# Electric Type" in result
    assert "Water" in result
    assert "Flying" in result
    assert "Ground" in result


# ---------------------------------------------------------------------------
# list_pokemon
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_pokemon_success(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(POKEMON_LIST_DATA)

    result = await list_pokemon(5, 0)

    assert "1. Bulbasaur" in result
    assert "5. Charmeleon" in result
    assert "1350" in result


@pytest.mark.asyncio
async def test_list_pokemon_clamps_limit(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(POKEMON_LIST_DATA)

    await list_pokemon(999, 0)

    call_url = _mock_client.get.call_args[0][0]
    assert "limit=100" in call_url


# ---------------------------------------------------------------------------
# get_evolution_chain
# ---------------------------------------------------------------------------


EVOLUTION_CHAIN_DATA = {
    "id": 10,
    "chain": {
        "species": {"name": "pichu", "url": ""},
        "evolution_details": [],
        "evolves_to": [
            {
                "species": {"name": "pikachu", "url": ""},
                "evolution_details": [
                    {"trigger": {"name": "level-up"}, "min_happiness": 220, "min_level": None, "item": None, "held_item": None, "known_move": None, "time_of_day": ""}
                ],
                "evolves_to": [
                    {
                        "species": {"name": "raichu", "url": ""},
                        "evolution_details": [
                            {"trigger": {"name": "use-item"}, "item": {"name": "thunder-stone", "url": ""}, "min_level": None, "min_happiness": None, "held_item": None, "known_move": None, "time_of_day": ""}
                        ],
                        "evolves_to": [],
                    }
                ],
            }
        ],
    },
}


@pytest.mark.asyncio
async def test_get_evolution_chain(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(EVOLUTION_CHAIN_DATA)

    result = await get_evolution_chain(10)

    assert "Pichu" in result
    assert "Pikachu" in result
    assert "Raichu" in result
    assert "Thunder Stone" in result


# ---------------------------------------------------------------------------
# get_move
# ---------------------------------------------------------------------------

THUNDERBOLT_DATA = {
    "id": 85,
    "name": "thunderbolt",
    "accuracy": 100,
    "effect_chance": 10,
    "pp": 15,
    "priority": 0,
    "power": 90,
    "damage_class": {"name": "special", "url": ""},
    "type": {"name": "electric", "url": ""},
    "target": {"name": "selected-pokemon", "url": ""},
    "generation": {"name": "generation-i", "url": ""},
    "effect_entries": [
        {
            "effect": "Has a $effect_chance% chance to paralyze.",
            "short_effect": "Has a $effect_chance% chance to paralyze.",
            "language": {"name": "en", "url": ""},
        }
    ],
    "meta": {
        "ailment": {"name": "paralysis", "url": ""},
        "category": {"name": "damage+ailment", "url": ""},
        "min_hits": None,
        "max_hits": None,
        "drain": 0,
        "healing": 0,
        "crit_rate": 0,
        "ailment_chance": 10,
        "flinch_chance": 0,
        "stat_chance": 0,
    },
}


@pytest.mark.asyncio
async def test_get_move(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(THUNDERBOLT_DATA)

    result = await get_move("thunderbolt")

    assert "Thunderbolt" in result
    assert "Power: 90" in result
    assert "PP: 15" in result
    assert "10% chance to paralyze" in result


# ---------------------------------------------------------------------------
# get_item
# ---------------------------------------------------------------------------

MASTER_BALL_DATA = {
    "id": 1,
    "name": "master-ball",
    "cost": 0,
    "fling_power": 10,
    "category": {"name": "standard-balls", "url": ""},
    "effect_entries": [
        {
            "effect": "Catches a wild Pokemon every time.",
            "short_effect": "Catches a Pokemon every time.",
            "language": {"name": "en", "url": ""},
        }
    ],
    "attributes": [{"name": "countable", "url": ""}],
    "held_by_pokemon": [],
    "sprites": {"default": "https://example.com/1.png"},
}


@pytest.mark.asyncio
async def test_get_item(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(MASTER_BALL_DATA)

    result = await get_item("master-ball")

    assert "Master Ball" in result
    assert "Catches a Pokemon every time" in result


# ---------------------------------------------------------------------------
# get_berry
# ---------------------------------------------------------------------------

CHERI_BERRY_DATA = {
    "id": 1,
    "name": "cheri",
    "growth_time": 3,
    "max_harvest": 5,
    "natural_gift_power": 60,
    "size": 20,
    "smoothness": 25,
    "soil_dryness": 15,
    "firmness": {"name": "soft", "url": ""},
    "flavors": [
        {"potency": 10, "flavor": {"name": "spicy", "url": ""}},
        {"potency": 0, "flavor": {"name": "dry", "url": ""}},
    ],
    "item": {"name": "cheri-berry", "url": ""},
    "natural_gift_type": {"name": "fire", "url": ""},
}


@pytest.mark.asyncio
async def test_get_berry(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(CHERI_BERRY_DATA)

    result = await get_berry("cheri")

    assert "Cheri Berry" in result
    assert "Spicy: 10" in result
    assert "Fire" in result


# ---------------------------------------------------------------------------
# get_pokemon_species
# ---------------------------------------------------------------------------

PIKACHU_SPECIES_DATA = {
    "id": 25,
    "name": "pikachu",
    "capture_rate": 190,
    "base_happiness": 50,
    "is_baby": False,
    "is_legendary": False,
    "is_mythical": False,
    "hatch_counter": 10,
    "color": {"name": "yellow", "url": ""},
    "shape": {"name": "quadruped", "url": ""},
    "habitat": {"name": "forest", "url": ""},
    "generation": {"name": "generation-i", "url": ""},
    "growth_rate": {"name": "medium", "url": ""},
    "egg_groups": [{"name": "ground", "url": ""}, {"name": "fairy", "url": ""}],
    "evolves_from_species": {"name": "pichu", "url": ""},
    "evolution_chain": {"url": "https://pokeapi.co/api/v2/evolution-chain/10/"},
    "flavor_text_entries": [
        {
            "flavor_text": "When several of these Pokemon gather, their electricity can cause lightning storms.",
            "language": {"name": "en", "url": ""},
            "version": {"name": "red", "url": ""},
        }
    ],
    "genera": [{"genus": "Mouse Pokemon", "language": {"name": "en", "url": ""}}],
}


@pytest.mark.asyncio
async def test_get_pokemon_species(_mock_client: AsyncMock):
    _mock_client.get.return_value = _mock_response(PIKACHU_SPECIES_DATA)

    result = await get_pokemon_species("pikachu")

    assert "Pikachu (#25)" in result
    assert "Mouse Pokemon" in result
    assert "lightning storms" in result
    assert "Evolution Chain ID: 10" in result
