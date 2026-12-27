"""Porównuje decyzje z oczekiwanymi.

    uv run python ocena.py            # to, co zapisał model (po teście w Claude Desktop)
    uv run python ocena.py --reguly   # same reguły bez modelu, jako punkt odniesienia
"""

import sys

import server


def policz(decyzje: dict) -> dict:
    oczekiwane = server.czytaj(server.DANE / "oczekiwane.json")
    sprawdzone = {n: d for n, d in decyzje.items() if n in oczekiwane}
    return {
        "sprawdzone": len(sprawdzone),
        "poprawne": sum(d == oczekiwane[n] for n, d in sprawdzone.items()),
        "bledne_wyplaty": sum(d == "WYPLATA" and oczekiwane[n] != "WYPLATA" for n, d in sprawdzone.items()),
        "wiersze": [(n, e, decyzje.get(n, "brak")) for n, e in sorted(oczekiwane.items())],
    }


def main() -> None:
    if "--reguly" in sys.argv:
        decyzje = {s["id"]: server.reguly(s)["rekomendacja"] for s in server.czytaj(server.DANE / "szkody.json")}
    else:
        projekty = server.czytaj(server.WYNIKI / "projekty.json", {})
        decyzje = {n: p["decyzja"] for n, p in projekty.items()}
    wynik = policz(decyzje)
    print(f"{'Szkoda':10}{'Oczekiwane':15}{'Otrzymane':15}")
    for numer, ma_byc, jest in wynik["wiersze"]:
        print(f"{numer:10}{ma_byc:15}{jest:15}{'OK' if ma_byc == jest else '' if jest == 'brak' else '<--'}")
    print(f"\nPoprawne: {wynik['poprawne']} z {wynik['sprawdzone']} sprawdzonych"
          f" | błędne wypłaty: {wynik['bledne_wyplaty']}")


if __name__ == "__main__":
    main()
