"""PokeAPI tools — registered on the shared ``mcp`` instance."""

from __future__ import annotations

import logging

from poke_mcp.server import fetch, mcp

logger = logging.getLogger("poke_mcp.tools")

# ---------------------------------------------------------------------------
# Pokemon
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_pokemon(name_or_id: str) -> str:
    """Get Pokemon details including stats, types, abilities, and sprites.

    Args:
        name_or_id: Pokemon name (lowercase, e.g. "pikachu") or Pokedex number
    """
    logger.info("get_pokemon(%s)", name_or_id)
    data = await fetch(f"pokemon/{name_or_id.lower().strip()}")
    if not data:
        return f"Pokemon '{name_or_id}' not found."

    name = data["name"].capitalize()
    pid = data["id"]
    types = ", ".join(t["type"]["name"].capitalize() for t in data["types"])
    height = data["height"] / 10
    weight = data["weight"] / 10
    exp = data["base_experience"] or "N/A"

    abilities: list[str] = []
    for a in data["abilities"]:
        label = a["ability"]["name"].replace("-", " ").title()
        if a["is_hidden"]:
            label += " (hidden)"
        abilities.append(f"- {label}")

    stats = {s["stat"]["name"]: s["base_stat"] for s in data["stats"]}
    hp = stats.get("hp", 0)
    atk = stats.get("attack", 0)
    dfn = stats.get("defense", 0)
    spa = stats.get("special-attack", 0)
    spd = stats.get("special-defense", 0)
    spe = stats.get("speed", 0)

    sprite = data["sprites"].get("front_default", "N/A")
    art = (
        (data["sprites"].get("other") or {})
        .get("official-artwork", {})
        .get("front_default", "")
    )

    return (
        f"# {name} (#{pid})\n"
        f"Type: {types}\n"
        f"Height: {height}m | Weight: {weight}kg\n"
        f"Base Experience: {exp}\n\n"
        f"## Stats\n"
        f"HP: {hp} | Attack: {atk} | Defense: {dfn}\n"
        f"Sp. Atk: {spa} | Sp. Def: {spd} | Speed: {spe}\n"
        f"Total: {hp + atk + dfn + spa + spd + spe}\n\n"
        f"## Abilities\n" + "\n".join(abilities) + "\n\n"
        f"## Sprites\n"
        f"Default: {sprite}\n"
        f"Official Artwork: {art}\n"
    )


@mcp.tool()
async def get_pokemon_species(name_or_id: str) -> str:
    """Get Pokemon species info: flavor text, habitat, egg groups, evolution chain, and more.

    Args:
        name_or_id: Pokemon species name or Pokedex number
    """
    logger.info("get_pokemon_species(%s)", name_or_id)
    data = await fetch(f"pokemon-species/{name_or_id.lower().strip()}")
    if not data:
        return f"Species '{name_or_id}' not found."

    name = data["name"].capitalize()
    pid = data["id"]

    flavor = ""
    for entry in reversed(data.get("flavor_text_entries", [])):
        if entry["language"]["name"] == "en":
            flavor = entry["flavor_text"].replace("\n", " ").replace("\f", " ")
            break

    genus = ""
    for g in data.get("genera", []):
        if g["language"]["name"] == "en":
            genus = g["genus"]
            break

    color = (data.get("color") or {}).get("name", "N/A")
    habitat = (data.get("habitat") or {}).get("name", "N/A")
    shape = (data.get("shape") or {}).get("name", "N/A")
    generation = (data.get("generation") or {}).get("name", "N/A")
    growth = (data.get("growth_rate") or {}).get("name", "N/A")
    capture = data.get("capture_rate", "N/A")
    happiness = data.get("base_happiness", "N/A")
    egg_groups = ", ".join(
        e["name"].capitalize() for e in data.get("egg_groups", [])
    )
    hatch = data.get("hatch_counter", "N/A")
    evolves_from = (data.get("evolves_from_species") or {}).get("name", None)
    evo_url = (data.get("evolution_chain") or {}).get("url", "")
    evo_id = evo_url.rstrip("/").split("/")[-1] if evo_url else "N/A"

    tags: list[str] = []
    if data.get("is_baby"):
        tags.append("Baby")
    if data.get("is_legendary"):
        tags.append("Legendary")
    if data.get("is_mythical"):
        tags.append("Mythical")
    tags_str = f" [{', '.join(tags)}]" if tags else ""

    return (
        f"# {name} (#{pid}) — {genus}{tags_str}\n"
        f"{flavor}\n\n"
        f"Color: {color} | Shape: {shape} | Habitat: {habitat}\n"
        f"Generation: {generation} | Growth Rate: {growth}\n"
        f"Capture Rate: {capture} | Base Happiness: {happiness}\n"
        f"Egg Groups: {egg_groups} | Hatch Counter: {hatch}\n"
        f"Evolves From: {evolves_from or 'None'}\n"
        f"Evolution Chain ID: {evo_id}\n"
    )


@mcp.tool()
async def list_pokemon(limit: int = 20, offset: int = 0) -> str:
    """List Pokemon with pagination.

    Args:
        limit: Number of Pokemon to return (1-100, default 20)
        offset: Starting position in the list (default 0)
    """
    logger.info("list_pokemon(limit=%s, offset=%s)", limit, offset)
    limit = min(max(1, limit), 100)
    offset = max(0, offset)
    data = await fetch(f"pokemon?limit={limit}&offset={offset}")
    if not data:
        return "Failed to fetch Pokemon list."

    total = data["count"]
    lines = [
        f"# Pokemon List (showing {offset + 1}-{offset + len(data['results'])} of {total})\n"
    ]
    for i, p in enumerate(data["results"], start=offset + 1):
        lines.append(f"{i}. {p['name'].capitalize()}")

    lines.append(f"\nUse offset={offset + limit} to see the next page.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Evolution
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_evolution_chain(chain_id: int) -> str:
    """Get a full evolution chain by its ID.

    Args:
        chain_id: Evolution chain ID (get it from get_pokemon_species)
    """
    logger.info("get_evolution_chain(%s)", chain_id)
    data = await fetch(f"evolution-chain/{chain_id}")
    if not data:
        return f"Evolution chain {chain_id} not found."

    def _walk(link: dict, depth: int = 0) -> list[str]:
        indent = "  " * depth
        species = link["species"]["name"].capitalize()
        lines: list[str] = []

        if depth == 0:
            lines.append(f"{indent}{species}")
        else:
            triggers: list[str] = []
            for d in link.get("evolution_details", []):
                trigger = (d.get("trigger") or {}).get("name", "unknown")
                parts = [f"via {trigger.replace('-', ' ')}"]
                if d.get("min_level"):
                    parts.append(f"at level {d['min_level']}")
                if d.get("min_happiness"):
                    parts.append(f"with happiness {d['min_happiness']}")
                if d.get("item"):
                    parts.append(
                        f"using {d['item']['name'].replace('-', ' ').title()}"
                    )
                if d.get("held_item"):
                    parts.append(
                        f"holding {d['held_item']['name'].replace('-', ' ').title()}"
                    )
                if d.get("known_move"):
                    parts.append(
                        f"knowing {d['known_move']['name'].replace('-', ' ').title()}"
                    )
                if d.get("time_of_day"):
                    parts.append(f"at {d['time_of_day']}")
                triggers.append(", ".join(parts))
            trigger_str = " | ".join(triggers) if triggers else ""
            lines.append(f"{indent}-> {species} ({trigger_str})")

        for child in link.get("evolves_to", []):
            lines.extend(_walk(child, depth + 1))
        return lines

    chain_lines = _walk(data["chain"])
    return f"# Evolution Chain #{chain_id}\n\n" + "\n".join(chain_lines) + "\n"


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_type(name_or_id: str) -> str:
    """Get type details including damage relations (super effective, resistances, immunities).

    Args:
        name_or_id: Type name (e.g. "fire", "electric") or ID
    """
    logger.info("get_type(%s)", name_or_id)
    data = await fetch(f"type/{name_or_id.lower().strip()}")
    if not data:
        return f"Type '{name_or_id}' not found."

    name = data["name"].capitalize()
    dr = data["damage_relations"]

    def _names(lst: list) -> str:
        return ", ".join(t["name"].capitalize() for t in lst) or "None"

    return (
        f"# {name} Type\n\n"
        f"## Attacking\n"
        f"Super effective (2x) against: {_names(dr['double_damage_to'])}\n"
        f"Not very effective (0.5x) against: {_names(dr['half_damage_to'])}\n"
        f"No effect (0x) against: {_names(dr['no_damage_to'])}\n\n"
        f"## Defending\n"
        f"Weak (2x) to: {_names(dr['double_damage_from'])}\n"
        f"Resistant (0.5x) to: {_names(dr['half_damage_from'])}\n"
        f"Immune (0x) to: {_names(dr['no_damage_from'])}\n"
    )


# ---------------------------------------------------------------------------
# Moves
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_move(name_or_id: str) -> str:
    """Get move details including power, accuracy, PP, type, and effects.

    Args:
        name_or_id: Move name (e.g. "thunderbolt", "fire-punch") or ID
    """
    logger.info("get_move(%s)", name_or_id)
    data = await fetch(f"move/{name_or_id.lower().strip()}")
    if not data:
        return f"Move '{name_or_id}' not found."

    name = data["name"].replace("-", " ").title()
    mid = data["id"]
    mtype = (data.get("type") or {}).get("name", "N/A").capitalize()
    dmg_class = (data.get("damage_class") or {}).get("name", "N/A").capitalize()
    power = data.get("power") or "—"
    accuracy = data.get("accuracy") or "—"
    pp = data.get("pp") or "—"
    priority = data.get("priority", 0)
    target = (data.get("target") or {}).get("name", "N/A").replace("-", " ").title()
    generation = (data.get("generation") or {}).get("name", "N/A")

    effect = ""
    for entry in data.get("effect_entries", []):
        if entry["language"]["name"] == "en":
            chance = data.get("effect_chance")
            text = entry["short_effect"]
            if chance is not None:
                text = text.replace("$effect_chance", str(chance))
            effect = text
            break

    meta = data.get("meta")
    meta_str = ""
    if meta:
        ailment = (meta.get("ailment") or {}).get("name", "none")
        category = (meta.get("category") or {}).get("name", "N/A")
        parts = [f"Category: {category.replace('-', ' ').title()}"]
        if ailment != "none":
            parts.append(
                f"Ailment: {ailment.replace('-', ' ').title()} "
                f"({meta.get('ailment_chance', 0)}%)"
            )
        if meta.get("drain"):
            parts.append(f"Drain: {meta['drain']}%")
        if meta.get("healing"):
            parts.append(f"Healing: {meta['healing']}%")
        if meta.get("crit_rate"):
            parts.append(f"Crit Rate: +{meta['crit_rate']}")
        if meta.get("flinch_chance"):
            parts.append(f"Flinch: {meta['flinch_chance']}%")
        meta_str = "\n## Meta\n" + " | ".join(parts) + "\n"

    return (
        f"# {name} (#{mid})\n"
        f"Type: {mtype} | Class: {dmg_class}\n"
        f"Power: {power} | Accuracy: {accuracy} | PP: {pp}\n"
        f"Priority: {priority} | Target: {target}\n"
        f"Generation: {generation}\n\n"
        f"Effect: {effect}\n"
        f"{meta_str}"
    )


# ---------------------------------------------------------------------------
# Abilities
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_ability(name_or_id: str) -> str:
    """Get ability details and which Pokemon have it.

    Args:
        name_or_id: Ability name (e.g. "overgrow", "lightning-rod") or ID
    """
    logger.info("get_ability(%s)", name_or_id)
    data = await fetch(f"ability/{name_or_id.lower().strip()}")
    if not data:
        return f"Ability '{name_or_id}' not found."

    name = data["name"].replace("-", " ").title()
    aid = data["id"]
    generation = (data.get("generation") or {}).get("name", "N/A")

    effect = ""
    short = ""
    for entry in data.get("effect_entries", []):
        if entry["language"]["name"] == "en":
            effect = entry["effect"]
            short = entry["short_effect"]
            break

    pokemon_list = data.get("pokemon", [])
    pokemon_lines: list[str] = []
    for p in pokemon_list[:30]:
        pname = p["pokemon"]["name"].capitalize()
        hidden = " (hidden)" if p["is_hidden"] else ""
        pokemon_lines.append(f"- {pname}{hidden}")

    extra = ""
    if len(pokemon_list) > 30:
        extra = f"\n... and {len(pokemon_list) - 30} more Pokemon"

    return (
        f"# {name} (#{aid})\n"
        f"Generation: {generation}\n\n"
        f"{short}\n\n"
        f"## Full Description\n{effect}\n\n"
        f"## Pokemon with this ability ({len(pokemon_list)} total)\n"
        + "\n".join(pokemon_lines)
        + extra
        + "\n"
    )


# ---------------------------------------------------------------------------
# Items
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_item(name_or_id: str) -> str:
    """Get item details including cost, category, and effects.

    Args:
        name_or_id: Item name (e.g. "master-ball", "potion") or ID
    """
    logger.info("get_item(%s)", name_or_id)
    data = await fetch(f"item/{name_or_id.lower().strip()}")
    if not data:
        return f"Item '{name_or_id}' not found."

    name = data["name"].replace("-", " ").title()
    iid = data["id"]
    cost = data.get("cost", 0)
    category = (data.get("category") or {}).get("name", "N/A").replace("-", " ").title()
    fling_power = data.get("fling_power")
    sprite = (data.get("sprites") or {}).get("default", "N/A")

    effect = ""
    short = ""
    for entry in data.get("effect_entries", []):
        if entry["language"]["name"] == "en":
            effect = entry["effect"]
            short = entry["short_effect"]
            break

    attrs = ", ".join(
        a["name"].replace("-", " ").title() for a in data.get("attributes", [])
    )

    held_by: list[str] = []
    for h in data.get("held_by_pokemon", [])[:10]:
        held_by.append(f"- {h['pokemon']['name'].capitalize()}")

    fling_str = f" | Fling Power: {fling_power}" if fling_power else ""

    result = (
        f"# {name} (#{iid})\n"
        f"Category: {category}\n"
        f"Cost: {cost}\n"
        f"Attributes: {attrs or 'None'}{fling_str}\n\n"
        f"{short}\n\n"
        f"## Full Description\n{effect}\n"
    )
    if held_by:
        result += "\n## Held by Pokemon\n" + "\n".join(held_by) + "\n"
    if sprite and sprite != "N/A":
        result += f"\nSprite: {sprite}\n"
    return result


# ---------------------------------------------------------------------------
# Locations
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_pokemon_encounters(name_or_id: str) -> str:
    """Get all locations where a Pokemon can be found.

    Args:
        name_or_id: Pokemon name or Pokedex number
    """
    logger.info("get_pokemon_encounters(%s)", name_or_id)
    data = await fetch(f"pokemon/{name_or_id.lower().strip()}/encounters")
    if data is None:
        return f"Pokemon '{name_or_id}' not found."
    if not data:
        return f"No wild encounters found for '{name_or_id}'."

    lines = [f"# Wild Encounters for {name_or_id.capitalize()}\n"]
    for loc in data[:20]:
        area = loc["location_area"]["name"].replace("-", " ").title()
        lines.append(f"## {area}")
        for vd in loc.get("version_details", []):
            version = vd["version"]["name"].capitalize()
            for enc in vd.get("encounter_details", []):
                method = enc["method"]["name"].replace("-", " ").title()
                chance = enc.get("chance", "?")
                min_lv = enc.get("min_level", "?")
                max_lv = enc.get("max_level", "?")
                lines.append(
                    f"  - {version}: {method}, Lv.{min_lv}-{max_lv}, {chance}% chance"
                )

    if len(data) > 20:
        lines.append(f"\n... and {len(data) - 20} more locations")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Berries
# ---------------------------------------------------------------------------


@mcp.tool()
async def get_berry(name_or_id: str) -> str:
    """Get berry details including growth, flavors, and natural gift info.

    Args:
        name_or_id: Berry name (e.g. "cheri", "oran") or ID
    """
    logger.info("get_berry(%s)", name_or_id)
    data = await fetch(f"berry/{name_or_id.lower().strip()}")
    if not data:
        return f"Berry '{name_or_id}' not found."

    name = data["name"].capitalize()
    bid = data["id"]
    growth = data.get("growth_time", "N/A")
    harvest = data.get("max_harvest", "N/A")
    size = data.get("size", "N/A")
    smoothness = data.get("smoothness", "N/A")
    soil = data.get("soil_dryness", "N/A")
    firmness = (data.get("firmness") or {}).get("name", "N/A").capitalize()
    gift_power = data.get("natural_gift_power", "N/A")
    gift_type = (data.get("natural_gift_type") or {}).get("name", "N/A").capitalize()
    item_name = (data.get("item") or {}).get("name", "N/A").replace("-", " ").title()

    flavors: list[str] = []
    for fl in data.get("flavors", []):
        if fl["potency"] > 0:
            flavors.append(f"- {fl['flavor']['name'].capitalize()}: {fl['potency']}")

    return (
        f"# {name} Berry (#{bid})\n"
        f"Item: {item_name}\n"
        f"Firmness: {firmness} | Size: {size}mm | Smoothness: {smoothness}\n"
        f"Growth Time: {growth}h per stage | Max Harvest: {harvest}\n"
        f"Soil Dryness: {soil}\n\n"
        f"## Natural Gift\n"
        f"Type: {gift_type} | Power: {gift_power}\n\n"
        f"## Flavors\n" + ("\n".join(flavors) if flavors else "None") + "\n"
    )
