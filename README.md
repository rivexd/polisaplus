# Polisa Plus: asystent drobnych szkód mieszkaniowych

Projekt zaliczeniowy 224390. Firma, klienci, OWU i ceny są fikcyjne.

**Jak to działa:** Claude Desktop sprawdza szkodę przez nasz serwer MCP i zapisuje projekt decyzji.
Człowiek zatwierdza go w `zatwierdz.py`. Klucz API nie jest potrzebny.

## Pliki
| Plik | Do czego |
| --- | --- |
| `server.py` | serwer MCP: 4 narzędzia, 2 zasoby, 2 prompty, reguły |
| `zatwierdz.py` | zatwierdzanie przez człowieka |
| `ocena.py` | porównuje decyzje modelu z oczekiwanymi |
| `sprawdz.py` | sprawdza instalację i wypisuje konfigurację |
| `koszty.py` | koszty i opłacalność |
| `dane/` | 14 szkód, cennik, OWU, oczekiwane decyzje |
| `tests/` | 26 testów automatycznych |

## Uruchomienie (Windows, PowerShell)
1. Zainstaluj Claude Desktop: https://claude.com/download
2. Zainstaluj uv: `winget install --id=astral-sh.uv -e`, potem otwórz nowe okno PowerShell.
3. W folderze projektu:
   ```powershell
   uv venv --python 3.13
   uv pip install -r requirements.txt
   uv run pytest -q tests
   uv run python sprawdz.py
   ```
   Testy: `26 passed`. `sprawdz.py`: `SERWER DZIAŁA` i gotowa konfiguracja.
4. Claude Desktop: Settings > Developer > Edit Config. W nowszych wersjach: Settings > Desktop app > Extensions > Local MCP servers > Edit config.
   Wklej konfigurację wypisaną przez `sprawdz.py`. Jeśli plik ma już zawartość, dodaj tylko blok `mcpServers`
   zaraz po pierwszym znaku `{` (po bloku musi być przecinek). Po restarcie serwer `polisa-plus` ma status `Running`.
5. Zamknij aplikację (File > Exit) i otwórz ponownie.

Na macOS kroki są te same; uv: https://docs.astral.sh/uv/getting-started/installation/

## Użycie
- W nowym czacie: `+` > Add from polisa-plus > `obsluz_szkode`, podaj numer `SZK-001`.
  Gdy w menu nie ma tej opcji, wklej treść szablonu ręcznie (z `server.py`, funkcja `obsluz_szkode`) i zmień numer szkody.
- Zatwierdzenie: `uv run python zatwierdz.py`
- Wyniki testu modelu: `uv run python ocena.py` (punkt odniesienia: `uv run python ocena.py --reguly`)
- Czyszczenie przed nową próbą: `uv run python zatwierdz.py --wyczysc`

## Dopisanie własnej szkody
Serwer czyta `dane/szkody.json` przy każdym wywołaniu, więc restart nie jest potrzebny.
1. Otwórz `dane/szkody.json`, skopiuj cały blok jednej szkody (od `{` do `}`) i wklej go na końcu listy, przed ostatnim `]`.
   Poprzedni blok musi kończyć się przecinkiem.
2. Zmień `id` na kolejny numer w postaci `SZK-015`, a także przyczynę, dokumenty, pozycje i opis.
   Kody pozycji muszą pochodzić z `dane/cennik.json` (np. `LAPTOP`, `PANELE_M2`). Przy kradzieży dodaj `"slady_wlamania": true` lub `false`,
   przy szkodzie z otwartym oknem `"okno_otwarte": true`.
3. Sprawdź plik: `uv run pytest -q tests`. Test `test_plik_ze_szkodami_jest_poprawny` wskaże błąd w numerze, wariancie albo kodzie pozycji.
4. W Claude Desktop uruchom prompt z numerem nowej szkody. Wynik oceń wzrokiem i zatwierdź w `zatwierdz.py`.
   Wpis w `dane/oczekiwane.json` jest potrzebny tylko dla `ocena.py`.

## Wynik testu modelu
Claude Desktop, model Sonnet 5.6, 22.12.2026, jeden przebieg (każda szkoda w osobnym czacie), 14 szkód: **13 z 14 zgodnych decyzji, 0 błędnych wypłat**.
Same reguły bez modelu: 12 z 14. Jedyna rozbieżność to SZK-008 (otwarte okno): model zapisał WERYFIKACJĘ zamiast ODMOWY,
bo szablon `obsluz_szkode` podaje otwarte okno jako przykład do weryfikacji. Człowiek zatwierdził odmowę (§6.2 OWU).
Szkody SZK-011 do SZK-014 dopisano po pierwszym teście 10 szkód, bez zmiany reguł i promptów.
Do testu wyłączono pamięć i przeszukiwanie czatów w Claude. Mała próba, więc wynik nie dowodzi ogólnej jakości.

![Wynik testów: pytest 26 passed i ocena.py 13 z 14](wyniki-testow.png)

## Awaria
Gdy Claude albo serwer nie działa, likwidator obsługuje sprawę ręcznie na podstawie `dane/owu.md` i `dane/cennik.json`.

## Ograniczenia
- Brak logowania: imię w `zatwierdz.py` wpisuje się ręcznie.
- Wykrywanie poleceń w opisie to prosty filtr, który da się obejść (SZK-010).
- Dane są syntetyczne. Nie wklejaj prawdziwych.
