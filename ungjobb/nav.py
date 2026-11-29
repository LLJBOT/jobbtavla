"""Pull NAV's job feed and write site/data/jobs.json.

Run: python -m ungjobb.nav
First run backfills BACKFILL_DAYS; later runs resume from the saved feed page.
"""
import concurrent.futures as cf
import json
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path

from ungjobb.guard import fetch_failure_too_high, with_retries
from ungjobb.store import apply_events, build_jobs
from ungjobb.student import build_students, plan_student_events, title_looks_student

BASE = "https://pam-stilling-feed.nav.no"
BACKFILL_DAYS = 60
CITIES = {"OSLO", "BERGEN", "TRONDHEIM"}
ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "state.json"
OUT = ROOT / "site" / "data" / "jobs.json"
OUT_STUDENTS = ROOT / "site" / "data" / "students.json"


def _get(url, token=None, headers=None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = f"Bearer {token}"

    def once():
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
            return r.read().decode()
    return with_retries(once)


def public_token():
    return _get(f"{BASE}/api/publicToken").strip().splitlines()[-1].strip()


def read_pages(token, start_page):
    """Yield (page_id, items) following next_url until the feed has nothing new."""
    if start_page:
        url, headers = f"{BASE}/api/v1/feed/{start_page}", {}
    else:
        since = datetime.now(timezone.utc) - timedelta(days=BACKFILL_DAYS)
        url, headers = f"{BASE}/api/v1/feed", {"If-Modified-Since": format_datetime(since, usegmt=True)}
    while url:
        page = json.loads(_get(url, token, headers))
        headers = {}
        yield page["id"], page.get("items", [])
        if not page.get("items") or not page.get("next_url"):
            return
        url = BASE + page["next_url"]


def fetch_ad(token, entry_url):
    try:
        return json.loads(_get(BASE + entry_url, token)).get("ad_content")
    except Exception as e:  # one bad ad should not stop the run
        print("skip", entry_url, e, file=sys.stderr)
        return None


def plan_events(latest, fetched):
    """latest: uuid -> feed item (last event wins). fetched: uuid -> ad_content or None
    for the Oslo ACTIVE ones. Returns (events, failed_fetch_count). Ads that are inactive
    or no longer in one of CITIES are removed; failed fetches produce no event so the old copy stays."""
    events, failed = [], 0
    for uuid, it in latest.items():
        fe = it["_feed_entry"]
        if fe["status"] != "ACTIVE" or fe.get("municipal") not in CITIES:
            events.append({"uuid": uuid, "status": "INACTIVE", "ad": None})
        elif fetched.get(uuid):
            events.append({"uuid": uuid, "status": "ACTIVE", "ad": fetched[uuid]})
        else:
            failed += 1
    return events, failed


def main():
    saved = json.loads(STATE.read_text()) if STATE.exists() else {"page": None, "ads": {}}
    saved.setdefault("students", {})
    token = public_token()
    latest, last_page = {}, saved["page"]
    for page_id, items in read_pages(token, saved["page"]):
        last_page = page_id
        for it in items:
            latest[it["_feed_entry"]["uuid"]] = it  # last event per ad wins
    print(f"{len(latest)} changed ads in feed")

    wanted = [it for it in latest.values() if it["_feed_entry"]["status"] == "ACTIVE" and (
        it["_feed_entry"].get("municipal") in CITIES or title_looks_student(it["_feed_entry"].get("title")))]
    with cf.ThreadPoolExecutor(16) as ex:
        ads = list(ex.map(lambda it: fetch_ad(token, it["url"]), wanted))
    fetched = {it["_feed_entry"]["uuid"]: ad for it, ad in zip(wanted, ads)}
    events, failed = plan_events(latest, fetched)
    s_events, s_failed = plan_student_events(latest, fetched)
    failed += s_failed
    if fetch_failure_too_high(failed, len(wanted)):
        sys.exit(f"{failed} of {len(wanted)} ads could not be fetched; not publishing")
    if failed:
        # Keep the old resume point so the failed ads are read again next run.
        print(f"{failed} ads could not be fetched; will retry next run", file=sys.stderr)
        last_page = saved["page"]
    state = apply_events(saved["ads"], events)
    students = apply_events(saved["students"], s_events)

    jobs = build_jobs(state, date.today())
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps({"page": last_page, "ads": state, "students": students}, ensure_ascii=False))
    student_jobs = build_students(students, date.today())
    OUT_STUDENTS.write_text(json.dumps({"updated": date.today().isoformat(), "jobs": student_jobs},
                                       ensure_ascii=False, indent=1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"updated": date.today().isoformat(), "jobs": jobs},
                              ensure_ascii=False, indent=1))
    print(f"{len(state)} live ads, {len(jobs)} youth jobs, {len(student_jobs)} student jobs")


if __name__ == "__main__":
    main()
