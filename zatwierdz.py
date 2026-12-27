"""Nadzór człowieka: tu i tylko tu projekt staje się decyzją.

    uv run python zatwierdz.py            # przegląd projektów
    uv run python zatwierdz.py --wyczysc  # usuń wyniki przed nową próbą
"""

import shutil
import sys

import server

WYBORY = {"w": "WYPLATA", "m": "ODMOWA", "u": "UZUPELNIENIE"}


def rozstrzygnij(numer: str, osoba: str, zatwierdzam: bool, decyzja: str | None = None, powod: str = "") -> dict:
    """Zapisuje decyzję człowieka. Projekt WERYFIKACJA wymaga wskazania decyzji i powodu."""
    projekty = server.czytaj(server.WYNIKI / "projekty.json", {})
    p = projekty[numer]
    if p["status"] != "PROJEKT":
        raise ValueError("Ta sprawa jest już rozstrzygnięta.")
    if not osoba.strip():
        raise ValueError("Podaj, kto podejmuje decyzję.")
    if zatwierdzam:
        koncowa = decyzja or p["decyzja"]
        if koncowa == "WERYFIKACJA":
            raise ValueError("WERYFIKACJA nie jest decyzją. Wybierz wypłatę, odmowę albo uzupełnienie.")
        if koncowa != p["decyzja"] and len(powod) < 10:
            raise ValueError("Zmiana decyzji wymaga uzasadnienia.")
        kwota = server.wycena(server.szkoda(numer))["kwota"] if koncowa == "WYPLATA" else 0.0
        p.update(status="ZATWIERDZONA", decyzja_koncowa=koncowa, kwota_koncowa=kwota)
    else:
        p.update(status="ODRZUCONA")
    p.update(zatwierdzil=osoba, powod=powod)
    server.zapisz("projekty.json", projekty)
    server.dziennik(f"człowiek: {p['status']}", numer)
    return p


def main() -> None:
    if "--wyczysc" in sys.argv:
        shutil.rmtree(server.WYNIKI, ignore_errors=True)
        print("Usunięto wyniki.")
        return
    projekty = server.czytaj(server.WYNIKI / "projekty.json", {})
    otwarte = [n for n, p in sorted(projekty.items()) if p["status"] == "PROJEKT"]
    if not otwarte:
        print("Nie ma projektów do zatwierdzenia.")
        return
    osoba = input("Twoje imię i nazwisko: ")
    for numer in otwarte:
        p, s = projekty[numer], server.szkoda(numer)
        print(f"\n=== {numer} ===\nOpis klienta: {s['opis']}\nProjekt: {p['decyzja']}, {p['kwota']:.2f} zł"
              f"\nUzasadnienie: {p['uzasadnienie']}")
        try:
            if p["decyzja"] == "WERYFIKACJA":
                w = input("[w]ypłata  [m] odmowa  [u]zupełnienie  [p]omiń: ").strip().lower()
                if w in WYBORY:
                    rozstrzygnij(numer, osoba, True, WYBORY[w], input("Powód: "))
                    print("Zapisano.")
            else:
                w = input("[z]atwierdź  [o]drzuć  [p]omiń: ").strip().lower()
                if w in ("z", "o"):
                    rozstrzygnij(numer, osoba, w == "z")
                    print("Zapisano.")
        except ValueError as blad:
            print("Nie zapisano:", blad)


if __name__ == "__main__":
    main()
