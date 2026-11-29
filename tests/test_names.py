import pytest

from ungjobb.classify import is_youth_fit
from ungjobb.names import category, short_title

SHOP = [{"level1": "Salg og service", "level2": "Salg, butikk- og varehandel"}]


def test_uses_nav_jobtitle_and_drops_employer_suffix():
    ad = {"title": "Liker du å kjøre bil – og i tillegg…", "jobtitle": "Sjåfør - Peppes Pizza Tåsen"}
    assert short_title(ad) == "Sjåfør"


def test_generic_jobtitle_falls_back_to_category_name():
    ad = {"title": "Medarbeidere søkes til Domino's Ullevål!", "jobtitle": "Medarbeidere",
          "occupationCategories": SHOP}
    assert short_title(ad) == "Butikkmedarbeider"


def test_missing_jobtitle_uses_category_name():
    ad = {"title": "Er du den nye selgeren ved 7-Eleven Schous Plass?", "jobtitle": "",
          "occupationCategories": SHOP}
    assert short_title(ad) == "Butikkmedarbeider"


def test_no_jobtitle_no_known_category_cuts_long_title_at_punctuation():
    ad = {"title": "Er du klar for en helt ny start som barnehagemedarbeider? Bli med oss!"}
    assert short_title(ad) == "Er du klar for en helt ny start som…"
    ad = {"title": "Kioskmedarbeider i Jul i Vinterland"}
    assert short_title(ad) == "Kioskmedarbeider i Jul i Vinterland"


def test_short_title_is_capitalised_and_trimmed():
    assert short_title({"title": "x", "jobtitle": "  renholdsarbeider "}) == "Renholdsarbeider"


@pytest.mark.parametrize("level1,expected", [
    ("Salg og service", "butikk"), ("Reiseliv og mat", "mat"), ("Helse og sosial", "omsorg"),
    ("Utdanning", "barn"), ("Kultur og kreative yrker", "kultur"), ("IT", "annet"), (None, "annet"),
])
def test_category_groups(level1, expected):
    ad = {"occupationCategories": [{"level1": level1, "level2": ""}] if level1 else []}
    assert category(ad) == expected


def test_doctor_category_is_not_youth_fit_even_with_neutral_title():
    ad = {"title": "Vi søker flere psykiatere med lidenskap for faget!", "extent": "Deltid",
          "occupationCategories": [{"level1": "Helse og sosial", "level2": "Lege"}]}
    assert not is_youth_fit(ad)


def test_all_caps_jobtitle_is_sentence_cased():
    assert short_title({"title": "x", "jobtitle": "TILKALLINGSVIKAR REALFAG"}) == "Tilkallingsvikar realfag"


@pytest.mark.parametrize("title,expected", [
    ("Deichman Grünerløkka søker unge arrangører", "Unge arrangører"),
    ("NTB søker sommervikarer til foto- og videoredaksjonen", "Sommervikarer til foto- og videoredaksjonen"),
    ("KIWI Hauketo søker etter låseansvarlig deltid 50 %", "Låseansvarlig deltid 50 %"),
])
def test_employer_soker_prefix_is_dropped(title, expected):
    assert short_title({"title": title}) == expected


def test_long_fallback_title_is_cut_at_a_word():
    t = short_title({"title": "Are you looking for meaningful work where you truly make everyday life possible for someone else"})
    assert len(t) <= 46 and t.endswith("…") and not t[:-1].endswith(" ")
