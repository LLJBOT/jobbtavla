import json
from datetime import date
from pathlib import Path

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
    assert set(job) == {"id", "title", "short", "cat", "employer", "area", "type", "under18",
                        "deadline", "published", "link"}
    assert job["short"] and job["cat"]
    assert "@" not in json.dumps(job)
    assert job["link"].startswith("https://arbeidsplassen.nav.no/")


def test_area_falls_back_to_oslo():
    assert to_job(dict(ADS["butikk20"], workLocations=[]))["area"] == "Oslo"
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
