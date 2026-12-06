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
    ("Kundekonsulent | Studenter | Ingen erfaring nødvendig", ""),
    ("Assistent AKS", "Barne- og ungdomsarbeider eller pedagogisk utdanning er en fordel."),
])
def test_review_false_negatives_stay_youth_fit(title, body):
    assert is_youth_fit({"title": title, "extent": "Deltid", "description": f"<p>{body}</p>"})


# --- Full audit (Nov 2026): requirements a 16-19-year-old usually lacks ---
from ungjobb.classify import hard_requirement


def _ad(body, title="Medarbeider"):
    return {"title": title, "extent": "Deltid", "description": body}


@pytest.mark.parametrize("body", [
    "<p>Kvalifikasjoner</p><ul><li>Førerkort klasse B</li><li>Godt humør</li></ul>",
    "<p>Du må ha gyldig førerkort klasse B.</p>",
    "<p>Må ha førerkort og snakke godt norsk</p>",
    "<p>-Har førerkort klasse B/BE</p>",
    "<p>Førerkort klasse B påkrevd.</p>",
    "<p>Har hatt førerkort i minst to år</p>",
    "<p>Kvalifikasjonskrav: Førerkort kl. B, norsk skriftlig</p>",
    "<p>Domino's på Ullevål stadion søker medarbeidere med førerkort.</p>",
    "<p>Søkjaren må ha førarkort klasse B.</p>",
])
def test_required_driving_licence_is_a_hard_requirement(body):
    assert hard_requirement(_ad(body)) == "førerkort"


@pytest.mark.parametrize("body", [
    "<p>Førerkort er en fordel, men ikke et krav.</p>",
    "<p>Førerkort klasse B er ønskelig</p>",
    "<p>Fordel med førerkort klasse B</p>",
    "<p>Førerkort er ikke nødvendig.</p>",
    "<p>Gjerne har førerkort og tilgang til bil</p>",
    "<p>Ønskede kvalifikasjoner:</p><ul><li>Førerkort klasse B og egen bil</li></ul>",
    "<p>Du trenger ikke å ha førerkort, men det er selvfølgelig et pluss</p>",
    "<p>Har førerkort (ikke et krav, men en fordel)</p>",
    "<p>Førerkort på bil er en stor fordel for stillingene.</p>",
    "<p>Det er fint om du har</p><ul><li>Erfaring med renhold</li><li>Førerkort klasse B</li></ul>",
    "<p>Førerkort klasse B er en forutsetning for flere av stillingene.</p>",
    "<p>Flere av stillingene forutsetter førerkort klasse B.</p>",
    "<p>For å arbeide i hjemmetjenesten må du ha førerkort for bil.</p>",
])
def test_optional_driving_licence_is_not_a_requirement(body):
    assert hard_requirement(_ad(body)) is None


@pytest.mark.parametrize("body", [
    "<p>Søkere må være minimum 20 år.</p>",
    "<p>Du må være over 25 år.</p>",
    "<p>Du bør være en mann mellom 20 og 35 år.</p>",
    "<p>Er i aldersgruppen 25 – 55</p>",
    "<p>Krav: Erfaring med kunder, 20 år +</p>",
    "<p>Ønskede kvalifikasjoner: Minimum 25 år.</p>",
    "<p>Grunnet stillingens art oppfordres søkere til over 23 år til å søke</p>",
])
def test_age_limit_of_20_or_more_is_a_hard_requirement(body):
    assert hard_requirement(_ad(body)) == "alder"


@pytest.mark.parametrize("body", [
    "<p>Du må ha erfaring med epilepsi fra tidligere.</p>",
    "<p>Må ha erfaring som matvert eller kantine/ kjøkkenarbeid.</p>",
    "<p>Krav til kompetanse: Erfaring - min 2 år</p>",
    "<p>Du må ha journalistisk erfaring og kunnskap om sport.</p>",
    "<p>Vi legger vekt på redaksjonell erfaring.</p>",
    "<p>Vi ser etter personer med erfaring fra servitør yrket</p>",
    "<p>Har salgserfaring fra tilsvarende bransje, gjerne varehandel</p>",
])
def test_required_experience_is_a_hard_requirement(body):
    assert hard_requirement(_ad(body)) == "erfaring"


@pytest.mark.parametrize("body", [
    "<p>Hva vi ser etter</p><ul><li>Erfaring med brukergruppen</li><li>Kunnskap om HOL kap. 9</li></ul>",
    "<ul><li>Erfaring med brukergruppen.</li></ul>",
    "<p>· Erfaringskompetanse med brukergruppen</p>",
])
def test_bare_experience_with_user_group_is_a_hard_requirement(body):
    assert hard_requirement(_ad(body)) == "erfaring"


@pytest.mark.parametrize("body", [
    "<p>Det er ikke krav om erfaring med brukergruppen, men det er en fordel</p>",
    "<p>Erfaring fra brukergruppen er ønskelig</p>",
    "<p>Erfaring med brukergruppen vektlegges</p>",
    "<p>Har du erfaring fra brukergruppen og ønsker et meningsfullt oppdrag?</p>",
])
def test_soft_experience_with_user_group_is_not_a_requirement(body):
    assert hard_requirement(_ad(body)) is None


def test_ordinary_entry_job_has_no_hard_requirement():
    body = ("<p>Erfaring er en fordel, men ikke et krav. Du må ha fylt 18 år. "
            "Vi gir deg opplæring. Jeg er en 25 år gammel kvinne.</p>")
    assert hard_requirement(_ad(body)) is None


def test_age_twenty_is_read_as_age_not_years_of_experience():
    ad = _ad("<p>Du må være minimum 20år\n erfaring fra restaurant er en fordel.</p>", "Servitør")
    assert hard_requirement(ad) == "alder"


def test_hard_requirement_removes_part_time_youth_job():
    assert not is_youth_fit(_ad("<p>Søkere må være minimum 20 år.</p>", "Servitør"))
