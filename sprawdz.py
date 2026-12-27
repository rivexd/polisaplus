"""Sprawdza, czy wszystko działa na tym komputerze, i wypisuje gotową konfigurację Claude Desktop.

    uv run python sprawdz.py
"""

import asyncio
import json
import shutil
from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

KATALOG = Path(__file__).resolve().parent


async def main() -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("Nie znaleziono programu uv. Zainstaluj go i otwórz nowe okno terminala.")
    argumenty = ["--directory", KATALOG.as_posix(), "run", "server.py"]
    # ten sam sposób uruchomienia, którego użyje Claude Desktop
    async with Client(stdio_client(StdioServerParameters(command=uv, args=argumenty)), mode="legacy") as klient:
        narzedzia = [t.name for t in (await klient.list_tools()).tools]
        zasoby = (await klient.list_resources()).resources
        prompty = (await klient.list_prompts()).prompts
        wynik = await klient.call_tool("estimate_payout", {"claim_id": "SZK-001"})
    kwota = json.loads(wynik.content[0].text)["kwota"]
    assert len(narzedzia) == 4 and len(zasoby) == 2 and len(prompty) == 2 and kwota == 3160.0
    print("SERWER DZIAŁA: 4 narzędzia, 2 zasoby, 2 prompty, wycena SZK-001 = 3160 zł\n")
    print("Wklej to do konfiguracji Claude Desktop:\n")
    print(json.dumps({"mcpServers": {"polisa-plus": {"command": Path(uv).as_posix(), "args": argumenty}}},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
