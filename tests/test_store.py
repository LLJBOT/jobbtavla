import json
from datetime import date
from pathlib import Path
import pytest

from ungjobb.store import apply_events, build_jobs, to_job

ADS = json.loads((Path(__file__).parent / "fixtures" / "ads.json").read_text())
TODAY = date(2026, 11, 28)


def ev(key, status="ACTIVE", **overrides):
    ad = dict(ADS[key], **overrides)
    return {"uuid": ad["uuid"], "status": status, "ad": ad}


def test_duplicate_uuid_is_kept_once():
    state = apply_events({}, [ev("butikk20"), ev("butikk20")])
    assert len(state) == 1


def test_active_then_inactive_removes_ad():
    state = apply_events({}, [ev("butikk20")])
    state = apply_events(state, [{"uuid": ADS["butikk20"]["uuid"], "status": "INACTIVE", "ad": None}])
    assert state == {}


def test_expired_ad_is_dropped():
    state = apply_events({}, [ev("butikk20", expires="2026-11-01T00:00:00+01:00")])
    assert build_jobs(state, TODAY) == []


def test_build_jobs_keeps_only_youth_fit_newest_first():
    state = apply_events({}, [
        ev("butikk20", published="2026-11-20T10:00:00+01:00", expires=None),
        ev("oppvask", published="2026-11-25T10:00:00+01:00", expires=None),
        ev("sykepleier", expires=None),
    ])
    titles = [j["title"] for j in build_jobs(state, TODAY)]
    assert len(titles) == 2
    assert titles[0].startswith("Dinner barcode")


def test_to_job_has_no_contact_details_and_expected_keys():
    job = to_job(ADS["butikk20"])
    assert set(job) == {"id", "title", "short", "cat", "employer", "area", "city", "lang", "englishOk", "type",
                        "under18", "deadline", "published", "link", "details"}
    assert set(job["details"]) == {"summary", "percent", "engagement", "start", "positions"}
    assert job["short"] and job["cat"]
    assert "@" not in json.dumps(job)
    assert job["link"].startswith("https://arbeidsplassen.nav.no/")


def test_area_never_invents_oslo():
    assert to_job(dict(ADS["butikk20"], workLocations=[]))["area"] == ""
    loc = [{"municipal": "BERGEN", "postalCode": "5003"}]
    assert to_job(dict(ADS["butikk20"], workLocations=loc))["area"] == "Bergen"
    loc = [{"city": "OSLO", "postalCode": "0150"}]
    assert to_job(dict(ADS["butikk20"], workLocations=loc))["area"] == "Oslo"


def test_under18_flag_from_age_mention():
    ad = dict(ADS["butikk20"], description="<p>Du må være fylt 16 år.</p>")
    assert to_job(ad)["under18"] is True
    assert to_job(ADS["butikk20"])["under18"] is False


def test_under18_flag_from_age_range():
    ad = dict(ADS["butikk20"], description="<p>Er du mellom 14-18 år og vil jobbe hos oss?</p>")
    assert to_job(ad)["under18"] is True
    ad = dict(ADS["butikk20"], description="<p>For deg mellom 15 og 19 år.</p>")
    assert to_job(ad)["under18"] is True


def test_client_age_range_is_not_under18_flag():
    ad = dict(ADS["butikk20"], description="<p>Vi har ungdommer i alderen 13-18 år på institusjonen.</p>")
    assert to_job(ad)["under18"] is False


def test_past_application_deadline_is_hidden():
    for due in ("2026-11-20", "2026-11-20T00:00:00", "20.11.2026"):
        state = apply_events({}, [ev("butikk20", expires="2026-12-18T00:00:00+01:00", applicationDue=due)])
        assert build_jobs(state, TODAY) == [], due


def test_unparseable_dates_do_not_crash_and_count_as_open():
    state = apply_events({}, [ev("butikk20", expires="01.12.2027", applicationDue="Snarest")])
    assert len(build_jobs(state, TODAY)) == 1
    state = apply_events({}, [ev("butikk20", expires="garbage", applicationDue="")])
    assert len(build_jobs(state, TODAY)) == 1


def test_details_summary_is_short_plain_text_cut_at_a_sentence():
    long = "<p>Vi søker en blid medarbeider.</p><p>" + "Du får jobbe i et hyggelig team. " * 20 + "</p>"
    d = to_job(dict(ADS["butikk20"], description=long))["details"]
    assert "<" not in d["summary"]
    assert len(d["summary"]) <= 320
    assert d["summary"].startswith("Vi søker en blid medarbeider.")
    assert d["summary"].endswith(".")


def test_details_summary_strips_emails_and_phone_numbers():
    ad = dict(ADS["butikk20"], description="<p>Send CV til ola.nordmann@firma.no eller ring 912 34 567. Velkommen!</p>")
    summary = to_job(ad)["details"]["summary"]
    assert "@" not in summary and "912" not in summary
    assert "Velkommen!" in summary


def test_details_percent_engagement_start_positions():
    ad = dict(ADS["butikk20"], title="BUTIKKMEDARBEIDER 20% STILLING", engagementtype="Fast",
              starttime="Etter avtale", positioncount="2")
    d = to_job(ad)["details"]
    assert d == {**d, "percent": "20 %", "engagement": "Fast", "start": "Etter avtale", "positions": "2"}


def test_job_has_no_street_address():
    ad = dict(ADS["butikk20"], workLocations=[{"address": "Storgata 1", "postalCode": "0155", "city": "OSLO"}])
    assert "Storgata" not in json.dumps(to_job(ad))


def test_city_comes_from_municipality():
    loc = [{"city": "BERGEN", "municipal": "BERGEN", "postalCode": "5003"}]
    assert to_job(dict(ADS["butikk20"], workLocations=loc))["city"] == "Bergen"
    assert to_job(dict(ADS["butikk20"], workLocations=[]))["city"] == ""


def test_language_detection():
    en = dict(ADS["butikk20"], title="F&B team member",
              description="<p>We are looking for a friendly team member who will join our team and help our guests with their orders. You will work with the best people in the city.</p>")
    no = dict(ADS["butikk20"], description="<p>Vi søker en blid medarbeider som har lyst til å jobbe med oss i butikken. Du er en del av et hyggelig team og det er gøy.</p>")
    assert to_job(en)["lang"] == "en"
    assert to_job(no)["lang"] == "no"
    assert to_job(dict(ADS["butikk20"], description=None))["lang"] == "no"


def test_english_ad_keeps_its_english_headline_as_short_name():
    ad = dict(ADS["butikk20"], title="Bagel Enthusiast Wanted - Join Emmas Bagels in Oslo", jobtitle="Bakeriarbeider",
              description="<p>We are looking for a happy person who will join our team. You will bake with us and our guests are the best.</p>")
    assert to_job(ad)["short"] == "Bagel Enthusiast Wanted"


@pytest.mark.parametrize("text", [
    "Du kan kommunisere på norsk eller engelsk.",
    "Gode kommunikasjonsevner på norsk og/eller engelsk.",
    "Du bør beherske norsk/svensk evt flytende engelsk.",
    "Snakke engelsk (og gjerne norsk/skandinavisk).",
    "English-speaking applicants are welcome.",
    "Communicate well in English or a Scandinavian language.",
    "Good communication in Norwegian and/or English.",
    "Arbeids språk er norsk eller engelsk som MÅ beherskes godt.",
    "Engelsk er et must for kommunikasjon, og litauisk er en fordel.",
])
def test_english_ok_phrases(text):
    ad = dict(ADS["butikk20"], description=f"<p>Vi søker en blid medarbeider til butikken. {text}</p>")
    assert to_job(ad)["englishOk"] is True


@pytest.mark.parametrize("text", [
    "Du må snakke godt norsk og grunnleggende engelsk.",
    "Taler og skriver godt norsk samt har grunnleggende kunnskaper i engelsk.",
    "Snakker både norsk og engelsk flytende.",
    "Kunne et skandinavisk språk samt engelsk.",
    "Vi har kunder fra hele verden.",
])
def test_norwegian_still_required_is_not_english_ok(text):
    ad = dict(ADS["butikk20"], description=f"<p>Vi søker en blid medarbeider til butikken. {text}</p>")
    assert to_job(ad)["englishOk"] is False


def test_patient_age_is_not_under18_flag():
    ad = dict(ADS["butikk20"], description="<p>Avdelingen behandler barn og ungdom under 18 år.</p>")
    assert to_job(ad)["under18"] is False


@pytest.mark.parametrize("text,expected", [
    ("Stillingen er på 36,92% fast.", "37 %"),
    ("Det er en 71.61% stilling.", "72 %"),
    ("Stilling på 50-100% etter avtale.", "50–100 %"),
    ("Deltid 20 % stilling.", "20 %"),
])
def test_percent_handles_decimals_and_ranges(text, expected):
    ad = dict(ADS["butikk20"], title="Medarbeider", description=f"<p>{text}</p>")
    assert to_job(ad)["details"]["percent"] == expected


def test_hand_checked_exclusions_are_never_published(monkeypatch):
    from ungjobb import store
    state = apply_events({}, [ev("butikk20", expires="2027-12-18T00:00:00+01:00")])
    uuid = next(iter(state))
    assert len(build_jobs(state, TODAY)) == 1
    monkeypatch.setattr(store, "EXCLUDED", {uuid: "krever erfaring fra bransjen"})
    assert build_jobs(state, TODAY) == []


def test_exclusion_file_lists_a_reason_for_every_ad():
    from ungjobb.store import EXCLUDED
    assert EXCLUDED and all(len(k) == 36 and v.strip() for k, v in EXCLUDED.items())
