import pytest

from ungjobb.student import is_student_job, student_field, student_kind, to_student


def ad(title, level1="Kontor og økonomi", sector="Privat", **kw):
    base = {"uuid": "u1", "title": title, "description": "", "sector": sector,
            "occupationCategories": [{"level1": level1, "level2": ""}],
            "workLocations": [{"municipal": "OSLO", "city": "OSLO"}]}
    return {**base, **kw}


@pytest.mark.parametrize("title", [
    "Summer Internship 2027 - bruk kunnskapen din til å løse utfordringer som betyr noe",
    "Søk Summer Internship i BAMA!",
    "Business Trainees",
    "Vi søker 100 sommerstudenter fra nord til sør!",
    "Er du vår nye studentmedarbeider til advokatfirma",
    "På jakt etter en deltidsjobb ved siden av studier? Bli med på Telenor-teamet!",
    "Product Designer Intern, Summer 2027",
    "Trainee i NAV Økonomi Stønad",
    "Kundekonsulent | Studenter | Ingen erfaring nødvendig",
    "Sommerjobb for studenter",
])
def test_student_titles_are_kept(title):
    assert is_student_job(ad(title))


@pytest.mark.parametrize("title", [
    "Seniorrådgiver internkontroll og risikostyring",
    "Rådgiver/seniorrådgiver for handelsregelverk og internasjonale virkemidler",
    "Intern rørlegger",
    "Salgskonsulent internett og TV",
    "Kjøkken- og internatassistent - inntil 100 % stilling",
    "Universitetslektor tilknyttet bachelor i internasjonal beredskap, Harstad , 30%",
    "Daglig leder / Forretningsutvikler – Bygg fremtidens Skybert i Norge og internasjonalt",
    "Internasjonal studieveileder – 100 % vikariat",
    "Førstekonsulent/seniorkonsulent til seksjon for opptak og internasjonalisering",
    "Vi søker motiverte personer med utenlandsk bakgrunn og høyere utdanning til vårt program",
])
def test_noise_titles_are_dropped(title):
    assert not is_student_job(ad(title))


@pytest.mark.parametrize("title,kind", [
    ("Summer Internship 2027", "internship"),
    ("NVE søker sommerstudenter for arbeid med flom og skred", "internship"),
    ("Product Designer Intern, Summer 2027", "internship"),
    ("Business Trainees", "trainee"),
    ("Graduate Programme 2027", "trainee"),
    ("Er du vår nye studentmedarbeider til advokatfirma", "studentjobb"),
])
def test_kind(title, kind):
    assert student_kind(ad(title)) == kind


@pytest.mark.parametrize("level1,field", [
    ("Kontor og økonomi", "business"), ("Salg og service", "business"), ("IT", "tech"),
    ("Bygg og anlegg", "teknikk"), ("Håndverkere", "teknikk"), ("Natur og miljø", "teknikk"),
    ("Helse og sosial", "helse"), ("Utdanning", "annet"), (None, "annet"),
])
def test_field(level1, field):
    assert student_field(ad("x", level1=level1)) == field


def test_to_student_adds_kind_field_sector_and_short_title():
    j = to_student(ad("Søk Summer Internship i BAMA!", sector="Privat"))
    assert j["kind"] == "internship" and j["field"] == "business" and j["sector"] == "privat"
    assert j["short"] == "Søk Summer Internship i BAMA"
    assert j["city"] == "Oslo" and "contactList" not in j


from datetime import date

from ungjobb.student import build_students, plan_student_events


def feed_item(uuid, title, status="ACTIVE", municipal="ARENDAL"):
    return {"url": f"/api/v1/feedentry/{uuid}",
            "_feed_entry": {"uuid": uuid, "status": status, "title": title, "municipal": municipal}}


def test_plan_keeps_student_titles_anywhere_in_norway_and_removes_the_rest():
    latest = {"a": feed_item("a", "Summer Internship 2027"),
              "b": feed_item("b", "Butikkmedarbeider"),
              "c": feed_item("c", "Business Trainees", status="INACTIVE")}
    events, failed = plan_student_events(latest, {"a": {"uuid": "a"}})
    assert {"uuid": "a", "status": "ACTIVE", "ad": {"uuid": "a"}} in events
    assert {"uuid": "b", "status": "INACTIVE", "ad": None} in events
    assert {"uuid": "c", "status": "INACTIVE", "ad": None} in events
    assert failed == 0


def test_plan_counts_failed_fetch():
    _, failed = plan_student_events({"a": feed_item("a", "Summer Internship 2027")}, {"a": None})
    assert failed == 1


def test_build_students_drops_expired_and_sorts_newest_first():
    state = {
        "x": ad("Summer Internship 2027", uuid="x", published="2026-11-20", applicationDue="2027-01-10"),
        "y": ad("Business Trainees", uuid="y", published="2026-11-25", applicationDue="2027-01-10"),
        "z": ad("Business Trainees", uuid="z", published="2026-11-26", applicationDue="2026-11-01"),
    }
    jobs = build_students(state, date(2026, 11, 29))
    assert [j["id"] for j in jobs] == ["y", "x"]


def test_student_job_requiring_driving_licence_is_dropped():
    ad = {"title": "Studentstilling sykepleier",
          "description": "<p>Kvalifikasjoner</p><ul><li>Sykepleierstudent</li><li>Må ha sertifikat kl B</li></ul>"}
    assert not is_student_job(ad)


def test_student_job_without_hard_requirements_stays():
    ad = {"title": "Sommerstudent 2027", "description": "<p>Førerkort er en fordel.</p>"}
    assert is_student_job(ad)
