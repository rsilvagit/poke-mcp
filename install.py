"""Installer for poke-mcp: copies .exe and configures AI IDEs automatically."""

import json
import os
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

# ── Visual helpers ────────────────────────────────────────────────────────

BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
CYAN = "\033[96m"
RESET = "\033[0m"

CHECKMARK = f"{GREEN}[OK]{RESET}"
CROSS = f"{RED}[FAIL]{RESET}"
ARROW = f"{CYAN}>>>{RESET}"
WARN = f"{YELLOW}[!]{RESET}"


def banner():
    print(f"""
{CYAN}{'=' * 52}
{BOLD}     PokeAPI MCP Server — Installer v2.0{RESET}
{CYAN}{'=' * 52}{RESET}
{DIM}  MCP server for AI IDEs | pokeapi.co/api/v2{RESET}
""")


def step(msg: str):
    print(f"  {ARROW} {msg}", end="", flush=True)


def ok(detail: str = ""):
    suffix = f"  {DIM}{detail}{RESET}" if detail else ""
    print(f"  {CHECKMARK}{suffix}")


def fail(detail: str = ""):
    suffix = f"  {DIM}{detail}{RESET}" if detail else ""
    print(f"  {CROSS}{suffix}")


def warn(msg: str):
    print(f"  {WARN} {msg}")


def pause():
    """Small delay for visual feedback."""
    time.sleep(0.3)


# ── IDE Targets ──────────────────────────────────────────────────────────

@dataclass
class IDETarget:
    name: str
    config_path_fn: Callable[[], Path]
    detect_fn: Callable[[], bool]


def _claude_desktop_config() -> Path:
    return Path(os.environ["APPDATA"]) / "Claude" / "claude_desktop_config.json"


def _claude_desktop_detected() -> bool:
    return (Path(os.environ["APPDATA"]) / "Claude").is_dir()


def _cursor_config() -> Path:
    return Path(os.environ["APPDATA"]) / "Cursor" / "User" / "globalStorage" / "cursor.mcp" / "mcp.json"


def _cursor_detected() -> bool:
    return (Path(os.environ["APPDATA"]) / "Cursor").is_dir()


def _windsurf_config() -> Path:
    return Path(os.environ["APPDATA"]) / "Codeium" / "windsurf" / "mcp_config.json"


def _windsurf_detected() -> bool:
    return (Path(os.environ["APPDATA"]) / "Codeium" / "windsurf").is_dir()


def _claude_code_config() -> Path:
    return Path(os.environ["USERPROFILE"]) / ".claude.json"


def _claude_code_detected() -> bool:
    return (Path(os.environ["USERPROFILE"]) / ".claude").is_dir()


IDE_TARGETS: list[IDETarget] = [
    IDETarget("Claude Desktop", _claude_desktop_config, _claude_desktop_detected),
    IDETarget("Cursor", _cursor_config, _cursor_detected),
    IDETarget("Windsurf", _windsurf_config, _windsurf_detected),
    IDETarget("Claude Code CLI", _claude_code_config, _claude_code_detected),
]


# ── Config helpers ───────────────────────────────────────────────────────

def configure_ide(target: IDETarget, exe_path: Path) -> bool:
    """Add pokeapi MCP server entry to an IDE's config file."""
    config_path = target.config_path_fn()
    try:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        if config_path.exists():
            config = json.loads(config_path.read_text(encoding="utf-8"))
        else:
            config = {}

        if "mcpServers" not in config:
            config["mcpServers"] = {}

        already = "pokeapi" in config["mcpServers"]
        config["mcpServers"]["pokeapi"] = {"command": str(exe_path)}

        config_path.write_text(
            json.dumps(config, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        label = "updated" if already else "added"
        ok(f"{target.name} — {label}")
        return True
    except (OSError, json.JSONDecodeError) as e:
        fail(f"{target.name} — {e}")
        return False


def unconfigure_ide(target: IDETarget) -> bool:
    """Remove pokeapi MCP server entry from an IDE's config file."""
    config_path = target.config_path_fn()
    try:
        if config_path.exists():
            config = json.loads(config_path.read_text(encoding="utf-8"))
            servers = config.get("mcpServers", {})
            if "pokeapi" in servers:
                del servers["pokeapi"]
                config_path.write_text(
                    json.dumps(config, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                ok(f"{target.name} — entry removed")
            else:
                ok(f"{target.name} — not configured, skipping")
        else:
            ok(f"{target.name} — config not found, skipping")
        return True
    except (OSError, json.JSONDecodeError) as e:
        fail(f"{target.name} — {e}")
        return False


# ── Paths ─────────────────────────────────────────────────────────────────

def get_install_dir() -> Path:
    return Path(os.environ["LOCALAPPDATA"]) / "poke-mcp"


def find_exe() -> Path | None:
    bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    script_dir = Path(__file__).parent
    candidates = [
        bundle_dir / "poke-mcp.exe",
        script_dir / "dist" / "poke-mcp.exe",
        script_dir / "poke-mcp.exe",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


# ── IDE selection ────────────────────────────────────────────────────────

def select_ides() -> list[IDETarget] | None:
    """Display IDE list with checkboxes and let user toggle selections."""
    detected = [t.detect_fn() for t in IDE_TARGETS]
    selected = list(detected)  # pre-select detected IDEs

    while True:
        print(f"\n  {BOLD}Select IDEs to configure:{RESET}\n")
        for i, target in enumerate(IDE_TARGETS):
            check = "x" if selected[i] else " "
            status = f"{GREEN}Detected{RESET}" if detected[i] else f"{DIM}Not found{RESET}"
            print(f"  {BOLD}[{i + 1}]{RESET} [{check}] {target.name:<20} ({status})")

        print(f"\n  {DIM}Toggle: type numbers (e.g. 1,3) | Enter: confirm | 0: cancel{RESET}")

        try:
            choice = input(f"\n  {ARROW} ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None

        if choice == "0":
            return None

        if choice == "":
            # Confirm current selection
            result = [t for t, s in zip(IDE_TARGETS, selected) if s]
            if not result:
                warn("No IDEs selected. Toggle at least one option.")
                continue
            return result

        # Toggle specified numbers
        for part in choice.split(","):
            part = part.strip()
            if part.isdigit():
                idx = int(part) - 1
                if 0 <= idx < len(IDE_TARGETS):
                    selected[idx] = not selected[idx]
                else:
                    warn(f"Invalid option: {part}")
            else:
                warn(f"Invalid input: {part}")


# ── Install ───────────────────────────────────────────────────────────────

def do_install(targets: list[IDETarget]):
    print(f"\n  {BOLD}Installing...{RESET}\n")

    # 1. Find exe
    step("Locating poke-mcp.exe")
    pause()
    exe_src = find_exe()
    if not exe_src:
        fail()
        print(f"\n  {RED}poke-mcp.exe not found. Run 'python build.py' first.{RESET}")
        return False
    ok(str(exe_src))

    # 2. Copy to install dir
    install_dir = get_install_dir()
    step(f"Copying to {install_dir}")
    pause()
    try:
        install_dir.mkdir(parents=True, exist_ok=True)
        dest = install_dir / "poke-mcp.exe"
        shutil.copy2(exe_src, dest)
        ok(f"{dest.stat().st_size / 1024 / 1024:.1f} MB")
    except OSError as e:
        fail(str(e))
        return False

    # 3. Configure selected IDEs
    print(f"\n  {BOLD}Configuring IDEs...{RESET}\n")
    success_count = 0
    for target in targets:
        step(f"Configuring {target.name}")
        pause()
        if configure_ide(target, dest):
            success_count += 1

    # Done
    ide_names = ", ".join(t.name for t in targets)
    print(f"""
{GREEN}{'=' * 52}{RESET}
  {CHECKMARK} {BOLD}Installation complete!{RESET}  ({success_count}/{len(targets)} IDEs configured)

  {DIM}Server:{RESET}   {dest}
  {DIM}IDEs:{RESET}     {ide_names}

  {YELLOW}{BOLD}Restart your IDEs to activate.{RESET}
{GREEN}{'=' * 52}{RESET}
""")
    return True


# ── Uninstall ─────────────────────────────────────────────────────────────

def do_uninstall():
    print(f"\n  {BOLD}Uninstalling...{RESET}\n")

    # 1. Remove config entries from all IDEs
    for target in IDE_TARGETS:
        step(f"Removing from {target.name}")
        pause()
        unconfigure_ide(target)

    # 2. Remove installed files
    install_dir = get_install_dir()
    print()
    step(f"Removing {install_dir}")
    pause()
    try:
        if install_dir.exists():
            shutil.rmtree(install_dir)
            ok("deleted")
        else:
            ok("not found, skipping")
    except OSError as e:
        fail(str(e))
        warn("Try closing all IDEs first and run again.")

    print(f"""
{GREEN}{'=' * 52}{RESET}
  {CHECKMARK} {BOLD}Uninstall complete!{RESET}

  {YELLOW}{BOLD}Restart your IDEs to apply changes.{RESET}
{GREEN}{'=' * 52}{RESET}
""")


# ── Menu ──────────────────────────────────────────────────────────────────

def menu():
    install_dir = get_install_dir()
    is_installed = (install_dir / "poke-mcp.exe").exists()

    if is_installed:
        status = f"{GREEN}Installed{RESET} at {DIM}{install_dir}{RESET}"
    else:
        status = f"{DIM}Not installed{RESET}"

    print(f"  Status: {status}\n")
    print(f"  {BOLD}[I]{RESET} Install / Reinstall")
    print(f"  {BOLD}[U]{RESET} Uninstall")
    print(f"  {BOLD}[Q]{RESET} Exit")
    print()

    while True:
        try:
            choice = input(f"  {ARROW} Choose an option (I/U/Q): ").strip().upper()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if choice == "I":
            targets = select_ides()
            if targets:
                do_install(targets)
            else:
                print(f"\n  {DIM}Cancelled.{RESET}\n")
            return
        elif choice == "U":
            if not is_installed:
                warn("Nothing to uninstall.")
                return
            confirm = input(f"  {WARN} Remove poke-mcp and its config from all IDEs? (y/N): ").strip().lower()
            if confirm == "y":
                do_uninstall()
            else:
                print(f"\n  {DIM}Cancelled.{RESET}\n")
            return
        elif choice == "Q":
            return
        else:
            warn("Invalid option. Type I, U, or Q.")


def main():
    # Enable ANSI colors on Windows
    os.system("")

    banner()
    menu()

    try:
        input(f"  {DIM}Press Enter to close...{RESET}")
    except EOFError:
        pass


if __name__ == "__main__":
    main()
