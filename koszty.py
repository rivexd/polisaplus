"""Koszty i opłacalność. Wszystkie liczby to ZAŁOŻENIA dla fikcyjnej firmy.

    uv run python koszty.py
"""

BAZA = dict(
    szkody=1500,               # drobne szkody miesięcznie
    min_dzis=45, min_agent=20, # minuty pracy likwidatora na szkodę
    wykorzystanie=0.6,         # jaka część oszczędzonego czasu daje realną wartość
    godzina=70,                # zł, pełny koszt godziny
    po_terminie_dzis=0.05, po_terminie_agent=0.02, koszt_spoznienia=150,
    tokeny_we=25000, tokeny_wy=4000, usd_we=2.0, usd_wy=10.0, kurs=4.0, zapas=1.2,  # cennik API Claude Sonnet 5.6: 2 USD / 10 USD za mln tokenów
    chmura=1500, utrzymanie=7500, kontrola=1750, zgodnosc=1500,  # zł miesięcznie
    wdrozenie=250000,          # zł jednorazowo; w pierwszych 3 miesiącach korzyści są liczone w połowie (rozruch)
)


def policz(**zmiany) -> dict:
    p = BAZA | zmiany
    model = (p["tokeny_we"] * p["usd_we"] + p["tokeny_wy"] * p["usd_wy"]) / 1e6 * p["kurs"] * p["zapas"]
    koszt_mies = model * p["szkody"] + p["chmura"] + p["utrzymanie"] + p["kontrola"] * p["szkody"] / 1500 + p["zgodnosc"]
    zysk_mies = (p["szkody"] * (p["min_dzis"] - p["min_agent"]) / 60 * p["godzina"] * p["wykorzystanie"]
                 + p["szkody"] * (p["po_terminie_dzis"] - p["po_terminie_agent"]) * p["koszt_spoznienia"])
    bilans, zwrot = -p["wdrozenie"], None
    for miesiac in range(1, 37):
        przed = bilans
        bilans += zysk_mies * (0.5 if miesiac <= 3 else 1) - koszt_mies  # 3 miesiące rozruchu
        if zwrot is None and bilans >= 0:
            zwrot = miesiac - 1 - przed / (bilans - przed)
    koszt_36 = p["wdrozenie"] + 36 * koszt_mies
    return {"model_na_szkode": model, "koszt_mies": koszt_mies, "zysk_mies": zysk_mies,
            "wynik_36": bilans, "roi_36": bilans / koszt_36, "zwrot_mies": zwrot,
            "koszt_szkody_dzis": p["min_dzis"] / 60 * p["godzina"],
            "koszt_szkody_agent": p["min_agent"] / 60 * p["godzina"] + (koszt_mies + p["wdrozenie"] / 36) / p["szkody"]}


SCENARIUSZE = {
    "pesymistyczny": dict(szkody=1000, min_agent=30, wykorzystanie=0.4, wdrozenie=350000, po_terminie_agent=0.05),
    "bazowy": {},
    "optymistyczny": dict(szkody=2200, min_agent=15, wykorzystanie=0.7, wdrozenie=200000),
}
WRAZLIWOSC = {
    "szkody 800 / 2200": (dict(szkody=800), dict(szkody=2200)),
    "czas z agentem 30 / 15 min": (dict(min_agent=30), dict(min_agent=15)),
    "wykorzystanie czasu 40% / 80%": (dict(wykorzystanie=0.4), dict(wykorzystanie=0.8)),
    "cena modelu x5 / Haiku 5.5": (dict(usd_we=10, usd_wy=50), dict(usd_we=0.1, usd_wy=0.5)),
}

if __name__ == "__main__":
    for nazwa, zmiany in SCENARIUSZE.items():
        w = policz(**zmiany)
        zwrot = f"{w['zwrot_mies']:.1f} mies." if w["zwrot_mies"] else "brak"
        print(f"{nazwa:14} wynik 36 mies.: {w['wynik_36']:>12,.0f} zł | ROI {w['roi_36']:>5.0%} | zwrot: {zwrot}")
    b = policz()
    print(f"\nKoszt miesięczny: {b['koszt_mies']:,.0f} zł (model na szkodę: {b['model_na_szkode']:.2f} zł)")
    print(f"Koszt szkody: dziś {b['koszt_szkody_dzis']:.2f} zł, z agentem {b['koszt_szkody_agent']:.2f} zł")
    print("\nWrażliwość (wynik 36 mies.):")
    for nazwa, (gorzej, lepiej) in WRAZLIWOSC.items():
        print(f"  {nazwa:32} {policz(**gorzej)['wynik_36']:>12,.0f}  /  {policz(**lepiej)['wynik_36']:>12,.0f}")
