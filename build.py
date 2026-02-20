"""Build script to generate poke-mcp.exe and install.exe with PyInstaller."""

import PyInstaller.__main__


def build_server():
    print("\n=== Building poke-mcp.exe (MCP server) ===\n")
    PyInstaller.__main__.run([
        "src/poke_mcp/__main__.py",
        "--onefile",
        "--name=poke-mcp",
        "--console",
        "--paths=src",
        "--collect-all=mcp",
        "--hidden-import=poke_mcp",
        "--hidden-import=poke_mcp.server",
        "--hidden-import=poke_mcp.tools",
        "--hidden-import=httpx",
        "--hidden-import=httpcore",
        "--hidden-import=anyio",
        "--hidden-import=anyio._backends",
        "--hidden-import=anyio._backends._asyncio",
        "--hidden-import=sniffio",
        "--hidden-import=certifi",
        "--hidden-import=h11",
        "--hidden-import=idna",
        "--hidden-import=pydantic",
        "--hidden-import=pydantic.deprecated",
        "--hidden-import=pydantic_settings",
        "--hidden-import=starlette",
        "--hidden-import=sse_starlette",
        "--hidden-import=uvicorn",
        "--noconfirm",
        "--clean",
    ])
    print("\n-> dist/poke-mcp.exe ready")


def build_installer():
    print("\n=== Building install.exe (installer) ===\n")
    PyInstaller.__main__.run([
        "install.py",
        "--onefile",
        "--name=install",
        "--console",
        "--add-data=dist/poke-mcp.exe;.",
        "--noconfirm",
    ])
    print("\n-> dist/install.exe ready")


if __name__ == "__main__":
    build_server()
    build_installer()
    print("\n=== Build complete! ===")
    print("Distribute: dist/install.exe (self-contained installer)")
