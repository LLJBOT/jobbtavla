import json
from pathlib import Path

import pytest

from ungjobb.classify import is_youth_fit, job_type, plain_text

ADS = json.loads((Path(__file__).parent / "fixtures" / "ads.json").read_text())


def test_part_time_shop_job_is_youth_fit_deltid():
    ad = ADS["butikk20"]
    assert is_youth_fit(ad)
    assert job_type(ad) == "deltid"


def test_dishwasher_extra_help_is_youth_fit_ekstrahjelp():
    ad = ADS["oppvask"]
    assert is_youth_fit(ad)
    assert job_type(ad) == "ekstrahjelp"


def test_nurse_is_not_youth_fit_even_with_weekend_word():
    assert not is_youth_fit(ADS["sykepleier"])


def test_trade_certificate_job_is_not_youth_fit():
    assert not is_youth_fit(ADS["energimontor"])


def test_feriejobb_is_sommerjobb():
    assert job_type(ADS["vgsom"]) == "sommerjobb"


def test_on_call_kindergarten_temp_is_youth_fit_vikar():
    ad = ADS["tilkalling"]
    assert is_youth_fit(ad)
    assert job_type(ad) == "vikar"


def test_vgs_alone_is_not_a_youth_signal():
    ad = {"title": "Journalist", "description": "<p>Jobb i VGs nyhetsavdeling</p>",
          "extent": "Heltid", "engagementtype": "Fast"}
    assert not is_youth_fit(ad)


def test_missing_fields_do_not_crash():
    ad = {"title": "Ekstrahjelp", "description": None, "workLocations": []}
    assert is_youth_fit(ad)
    assert job_type(ad) == "ekstrahjelp"


def test_plain_text_strips_tags_and_handles_none():
    assert plain_text("<p>Hei <b>du</b></p>").split() == ["Hei", "du"]
    assert plain_text(None) == ""


@pytest.mark.parametrize("title", [
    "Universitetslektor i norsk tegnspråk",
    "Barnehagelærer i liten by-oase",
    "Elverhøy skole søker kontaktlærer i 50% stilling",
    "Researcher in Wargaming",
    "Kokk – Helt Vilt Mathallen",
    "Massasjeterapeuter til DaiKai",
    "Digital Markedsfører",
    "To universitetslektorer i akkompagnement",
    "Vi søker dyktige møbelmontører i Oslo",
    "Skarpt blikk? Se hit! Randstad Care søker radiolog",
    "Fast medlem og varamedlemmer i steriliseringsnemnda",
    "Ledig stilling som spesialetterforskar i etterforskingsavdelinga",
    "Associate Professor in cell biology",
    "Webredaktør - Bertel O. Steen",
    "Product Designer Intern, Summer 2027",
    "Tannhelsesekretær søkes til fast stilling",
    "Taxisjåfør",
])
def test_qualified_part_time_titles_are_not_youth_fit(title):
    assert not is_youth_fit({"title": title, "extent": "Deltid", "description": ""})


@pytest.mark.parametrize("title", [
    "Barnehageassistent", "Renholder deltid.", "20% Butikkselger VIC Røa Torg",
    "Assistent på Korsvoll AKS", "Tilkallingsvikar gaming senter",
])
def test_entry_level_part_time_titles_stay_youth_fit(title):
    assert is_youth_fit({"title": title, "extent": "Deltid", "description": ""})


def test_student_word_in_fulltime_ad_body_is_not_a_signal():
    ad = {"title": "Senior Engineer", "extent": "Heltid", "engagementtype": "Fast",
          "description": "<p>You will support our students and staff.</p>"}
    assert not is_youth_fit(ad)
    ad = {"title": "Kantor", "extent": "Heltid", "description": "<p>Stillingen er en 60 % stilling.</p>"}
    assert not is_youth_fit(ad)


@pytest.mark.parametrize("title", [
    "Fastlege", "Spesialsykepleier", "Prosjektingeniør", "Seniorrådgiver", "Systemutvikler",
    "Barnevernspedagog", "Advokatfullmektig", "Spesialpsykolog", "Software Engineer",
    "Legespesialist i deltid", "Sykehuset søker onkolog",
])
def test_compound_and_english_professional_titles_are_not_youth_fit(title):
    assert not is_youth_fit({"title": title, "extent": "Deltid", "description": ""})


def test_nav_jobtitle_is_also_checked_for_exclusions():
    ad = {"title": "Vi søker etter en fleksibel sjåfører med provisjon lønn etteravtale !",
          "jobtitle": "Taxisjåfør", "extent": "Deltid", "description": ""}
    assert not is_youth_fit(ad)


@pytest.mark.parametrize("title,jobtitle", [
    ("Domino's Kokstad jakter på flere pizzaentusiaster!", "Sjåfører og skiftledere"),
    ("Barnehageassistent", "Pedagogisk medarbeider"),
    ("På jakt etter en deltidsjobb ved siden av studier? Bli med på laget", "Kunderådgiver"),
])
def test_broad_nav_jobtitles_do_not_exclude_entry_jobs(title, jobtitle):
    assert is_youth_fit({"title": title, "jobtitle": jobtitle, "extent": "Deltid", "description": ""})


# --- Review round 2: skilled jobs that slipped in as "Deltid" ---

@pytest.mark.parametrize("title,jobtitle", [
    ("Accounts", "Regnskapsansvarlig"),
    ("Lastebilsjåfør C1, C & CE - Til diverse bemanningsoppdrag", "Sjåfør - Lastebil/ Vogntog"),
    ("Undervisningsstilling i Samfunnsøkonomi 1 og 2", "Undervisningsstilling"),
    ("Førstekonsulent/seniorkonsulent ved Holbergprisen", ""),
    ("Fagkonsulent - Saksbehandler for TT", ""),
    ("Permanent makeup-artist (PMU) søkes – 50 % stilling", "Hudpleier"),
    ("Hundefrisør med erfaring", "Hundefrisør"),
    ("Personlig trener", "Personlig trener"),
    ("Experienced movers wanted! Apply now", "Mover"),
    ("Nattevakt til Barneverninstitusjon", "Nattevakt"),
])
def test_skilled_part_time_titles_are_not_youth_fit(title, jobtitle):
    assert not is_youth_fit({"title": title, "jobtitle": jobtitle, "extent": "Deltid", "description": ""})


@pytest.mark.parametrize("body", [
    "We need someone with at least 15 years’ experience with Norwegian accounting.",
    "Vi søker sjåfører med førerkort klasse C1, C og CE.",
    "Vi søker deg som: Har egen El-bil og gyldig førerkort.",
    "Du må ha egen bil.",
    "Krav: minimum 3-årig høgskole innen helsefag.",
    "Kvalifikasjoner: Formell undervisningskompetanse og pedagogisk utdanning.",
    "We are looking for experienced canteen assistants for rotational work.",
    "Minst 2 års erfaring fra tilsvarende stilling.",
])
def test_body_requirements_exclude_part_time_job(body):
    ad = {"title": "Medarbeider", "extent": "Deltid", "description": f"<p>{body}</p>"}
    assert not is_youth_fit(ad)


@pytest.mark.parametrize("body", [
    "Erfaring er en fordel, men ikke et krav.",
    "Vi gir deg verdifull erfaring og opplæring.",
    "Har du førerkort klasse B er det en fordel.",
    "Du blir en del av et team med erfarne kolleger.",
])
def test_soft_experience_wording_keeps_entry_job(body):
    ad = {"title": "Butikkmedarbeider", "extent": "Deltid", "description": f"<p>{body}</p>"}
    assert is_youth_fit(ad)


@pytest.mark.parametrize("title,body", [
    ("BPA-assistenter søkes", "Førerkort klasse B og egen bil er ikke et krav."),
    ("Fast helgestilling i Åsane nord", "Alle som bor her har egen bil."),
    ("Indi Gastrobar søker ny servitør", "Du må være minimum 20år\n erfaring fra restaurant er en fordel."),
    ("Kundekonsulent | Studenter | Ingen erfaring nødvendig", ""),
    ("Assistent AKS", "Barne- og ungdomsarbeider eller pedagogisk utdanning er en fordel."),
])
def test_review_false_negatives_stay_youth_fit(title, body):
    assert is_youth_fit({"title": title, "extent": "Deltid", "description": f"<p>{body}</p>"})
