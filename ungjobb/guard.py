"""Safety checks so a bad night at NAV never replaces a good list with a broken one.

Run as a script before publishing:
    python -m ungjobb.guard https://lljbot.github.io/jobbtavla/data
It compares the freshly built site/data/*.json with what is live now and exits 1 if
the new list looks broken. The live site then simply keeps yesterday's list.
"""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

MAX_FAILED_SHARE = 0.05   # more than 5 % of ad downloads failed -> stop
MIN_JOBS, MIN_STUDENTS = 20, 5
KEEP_JOBS, KEEP_STUDENTS = 0.7, 0.5  # new count must be at least this share of the live count

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


def with_retries(fn, tries=3, wait=time.sleep):
    for attempt in range(tries):
        try:
            return fn()
        except Exception:
            if attempt == tries - 1:
                raise
            wait(2 ** attempt * 5)


def fetch_failure_too_high(failed, wanted):
    return wanted > 0 and failed / wanted > MAX_FAILED_SHARE


def safe_to_publish(new, live, allow_drop=False):
    """new/live: {"jobs": n, "students": n}. live is None when the site has no data yet.
    allow_drop skips the comparison with the live site (for a deliberate cleanup, started by hand)."""
    if new["jobs"] < MIN_JOBS:
        return False, f"only {new['jobs']} jobs"
    if new["students"] < MIN_STUDENTS:
        return False, f"only {new['students']} students"
    if live and not allow_drop:
        if new["jobs"] < live["jobs"] * KEEP_JOBS:
            return False, f"jobs fell from {live['jobs']} to {new['jobs']}"
        if new["students"] < live["students"] * KEEP_STUDENTS:
            return False, f"students fell from {live['students']} to {new['students']}"
    return True, "ok"


def _count(text):
    return len(json.loads(text)["jobs"])


def main(live_base):
    new = {"jobs": _count((DATA / "jobs.json").read_text()),
           "students": _count((DATA / "students.json").read_text())}
    try:
        live = {name: _count(urllib.request.urlopen(f"{live_base}/{file}", timeout=30).read().decode())
                for name, file in (("jobs", "jobs.json"), ("students", "students.json"))}
    except Exception as e:
        print("could not read the live site, using the absolute floor only:", e)
        live = None
    allow = os.environ.get("ALLOW_DROP") == "true"
    ok, why = safe_to_publish(new, live, allow_drop=allow)
    print(f"new {new}, live {live}: {why}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
