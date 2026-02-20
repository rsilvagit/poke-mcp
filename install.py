"""Installer for poke-mcp: copies .exe and configures Claude Desktop automatically."""

import json
import os
import shutil
import sys
import time
from pathlib import Path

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
{BOLD}     PokeAPI MCP Server — Installer v1.0{RESET}
{CYAN}{'=' * 52}{RESET}
{DIM}  MCP server for Claude Desktop | pokeapi.co/api/v2{RESET}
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


# ── Paths ─────────────────────────────────────────────────────────────────

def get_install_dir() -> Path:
    return Path(os.environ["LOCALAPPDATA"]) / "poke-mcp"


def get_claude_config_path() -> Path:
    return Path(os.environ["APPDATA"]) / "Claude" / "claude_desktop_config.json"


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


# ── Install ───────────────────────────────────────────────────────────────

def do_install():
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

    # 3. Configure Claude Desktop
    config_path = get_claude_config_path()
    step("Configuring Claude Desktop")
    pause()
    try:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        if config_path.exists():
            config = json.loads(config_path.read_text(encoding="utf-8"))
        else:
            config = {}

        if "mcpServers" not in config:
            config["mcpServers"] = {}

        already = "pokeapi" in config["mcpServers"]
        config["mcpServers"]["pokeapi"] = {"command": str(dest)}

        config_path.write_text(
            json.dumps(config, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        label = "updated" if already else "added"
        ok(label)
    except (OSError, json.JSONDecodeError) as e:
        fail(str(e))
        return False

    # Done
    print(f"""
{GREEN}{'=' * 52}{RESET}
  {CHECKMARK} {BOLD}Installation complete!{RESET}

  {DIM}Server:{RESET}   {dest}
  {DIM}Config:{RESET}   {config_path}

  {YELLOW}{BOLD}Restart Claude Desktop to activate.{RESET}
{GREEN}{'=' * 52}{RESET}
""")
    return True


# ── Uninstall ─────────────────────────────────────────────────────────────

def do_uninstall():
    print(f"\n  {BOLD}Uninstalling...{RESET}\n")

    install_dir = get_install_dir()
    config_path = get_claude_config_path()

    # 1. Remove config entry
    step("Removing from Claude Desktop config")
    pause()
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
                ok("entry removed")
            else:
                ok("not configured, skipping")
        else:
            ok("config not found, skipping")
    except (OSError, json.JSONDecodeError) as e:
        fail(str(e))

    # 2. Remove installed files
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
        warn("Try closing Claude Desktop first and run again.")

    print(f"""
{GREEN}{'=' * 52}{RESET}
  {CHECKMARK} {BOLD}Uninstall complete!{RESET}

  {YELLOW}{BOLD}Restart Claude Desktop to apply changes.{RESET}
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
    print(f"  {BOLD}[1]{RESET} Install / Reinstall")
    print(f"  {BOLD}[2]{RESET} Uninstall")
    print(f"  {BOLD}[3]{RESET} Exit")
    print()

    while True:
        try:
            choice = input(f"  {ARROW} Choose an option (1/2/3): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if choice == "1":
            do_install()
            return
        elif choice == "2":
            if not is_installed:
                warn("Nothing to uninstall.")
                return
            confirm = input(f"  {WARN} Remove poke-mcp and its config? (y/N): ").strip().lower()
            if confirm == "y":
                do_uninstall()
            else:
                print(f"\n  {DIM}Cancelled.{RESET}\n")
            return
        elif choice == "3":
            return
        else:
            warn("Invalid option. Type 1, 2, or 3.")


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
