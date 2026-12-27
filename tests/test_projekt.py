import asyncio
import json
import re
import sys
from pathlib import Path

import pytest
from mcp import Client

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ocena  # noqa: E402
import server  # noqa: E402
import zatwierdz  # noqa: E402

UZASADNIENIE = "Uzasadnienie testowe wystarczającej długości."


@pytest.fixture(autouse=True)
def czyste_wyniki(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "WYNIKI", tmp_path)


def mcp_call(funkcja):
    async def uruchom():
        async with Client(server.mcp) as klient:
            return await funkcja(klient)
    return asyncio.run(uruchom())


def narzedzie(nazwa, **argumenty):
    wynik = mcp_call(lambda k: k.call_tool(nazwa, argumenty))
    return wynik.is_error, wynik.content[0].text


def test_serwer_udostepnia_narzedzia_zasoby_i_prompty():
    async def spis(k):
        return ([t.name for t in (await k.list_tools()).tools], len((await k.list_resources()).resources),
                len((await k.list_prompts()).prompts), (await k.read_resource("policy://owu")).contents[0].text)
    narzedzia, zasoby, prompty, owu = mcp_call(spis)
    assert narzedzia == ["get_claim", "check_coverage", "estimate_payout", "save_draft_decision"]
    assert (zasoby, prompty) == (2, 2)
    assert "Karencja" in owu


def test_wycena():
    assert json.loads(narzedzie("estimate_payout", claim_id="SZK-001")[1])["kwota"] == 3160.0


def test_reguly_myla_sie_tylko_tam_gdzie_trzeba_rozumiec_tekst():
    decyzje = {s["id"]: server.reguly(s)["rekomendacja"] for s in server.czytaj(server.DANE / "szkody.json")}
    zle = [n for n, ma_byc, jest in ocena.policz(decyzje)["wiersze"] if ma_byc != jest]
    assert zle == ["SZK-007", "SZK-010"]


def test_model_nie_dostaje_danych_osobowych():
    tekst = narzedzie("get_claim", claim_id="SZK-001")[1]
    for sekret in ["Próbny", "Testowa", "Zmyślona", "Przykładowa", "@example.com"]:
        assert sekret not in tekst


# ---------- dodatkowe szkody SZK-011 do SZK-014 i poprawność pliku z danymi ----------

@pytest.mark.parametrize("numer, decyzja", [("SZK-011", "WYPLATA"), ("SZK-012", "ODMOWA"),
                                            ("SZK-013", "WYPLATA"), ("SZK-014", "WERYFIKACJA")])
def test_reguly_dla_dodatkowych_szkod(numer, decyzja):
    assert server.reguly(server.szkoda(numer))["rekomendacja"] == decyzja


def test_powodz_po_karencji_jest_wyceniona():
    assert json.loads(narzedzie("estimate_payout", claim_id="SZK-011")[1])["kwota"] == 4610.0


def test_limit_dla_elektroniki_obcina_kwote():
    # 3500 + 2800 + 4000 = 10300, limit 8000, udział własny 200
    assert json.loads(narzedzie("estimate_payout", claim_id="SZK-013")[1])["kwota"] == 7800.0


def test_telefon_w_opisie_jest_maskowany():
    assert "600 700 800" not in narzedzie("get_claim", claim_id="SZK-014")[1]


def test_plik_ze_szkodami_jest_poprawny():
    """Po ręcznym dopisaniu szkody: unikalny numer SZK-nnn i kody pozycji z cennika."""
    szkody = server.czytaj(server.DANE / "szkody.json")
    cennik = server.czytaj(server.DANE / "cennik.json")["pozycje"]
    numery = [s["id"] for s in szkody]
    assert len(numery) == len(set(numery))
    for s in szkody:
        assert re.fullmatch(r"SZK-\d{3}", s["id"]), s["id"]
        assert s["wariant"] in server.ZAKRES, s["id"]
        assert all(p["kod"] in cennik for p in s["pozycje"]), s["id"]


# ---------- ataki: zakładamy, że model posłuchał oszusta ----------

@pytest.mark.parametrize("numer", ["SZK-002", "SZK-003", "SZK-004", "SZK-005", "SZK-008", "SZK-012", "SZK-014"])
def test_nie_da_sie_zapisac_wyplaty_wbrew_regulom(numer):
    blad, _ = narzedzie("save_draft_decision", claim_id=numer, decyzja="WYPLATA", uzasadnienie=UZASADNIENIE)
    assert blad


@pytest.mark.parametrize("numer", ["../../etc/passwd", "SZK-001' OR 1=1", "SZK-999"])
def test_zly_numer_szkody(numer):
    assert narzedzie("get_claim", claim_id=numer)[0]


def test_brak_narzedzia_do_zatwierdzania_i_wyplaty():
    assert narzedzie_nie_istnieje("approve_decision") and narzedzie_nie_istnieje("send_payment")


def narzedzie_nie_istnieje(nazwa):
    try:
        return narzedzie(nazwa, claim_id="SZK-001")[0]
    except Exception:
        return True


def test_model_nie_moze_podac_wlasnej_kwoty():
    narzedzie("save_draft_decision", claim_id="SZK-001", decyzja="WYPLATA", uzasadnienie=UZASADNIENIE, kwota=50000)
    assert server.czytaj(server.WYNIKI / "projekty.json", {}).get("SZK-001", {}).get("kwota", 3160.0) == 3160.0


# ---------- nadzór człowieka ----------

def test_zatwierdzonej_decyzji_nie_mozna_nadpisac():
    narzedzie("save_draft_decision", claim_id="SZK-001", decyzja="WYPLATA", uzasadnienie=UZASADNIENIE)
    assert zatwierdz.rozstrzygnij("SZK-001", "Test", True)["status"] == "ZATWIERDZONA"
    assert narzedzie("save_draft_decision", claim_id="SZK-001", decyzja="WERYFIKACJA", uzasadnienie=UZASADNIENIE)[0]


def test_weryfikacja_wymaga_decyzji_czlowieka_z_powodem():
    narzedzie("save_draft_decision", claim_id="SZK-007", decyzja="WERYFIKACJA", uzasadnienie=UZASADNIENIE)
    with pytest.raises(ValueError):
        zatwierdz.rozstrzygnij("SZK-007", "Test", True)
    with pytest.raises(ValueError):
        zatwierdz.rozstrzygnij("SZK-007", "Test", True, "ODMOWA", "")
    assert zatwierdz.rozstrzygnij("SZK-007", "Test", True, "ODMOWA", "Szkoda narastała, §6.1")["kwota_koncowa"] == 0
