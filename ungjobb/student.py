"""Internships, trainee programmes and student jobs from NAV, for the Student tab."""
import re

from ungjobb.classify import hard_requirement
from ungjobb.names import short_title
from ungjobb.store import to_job

# Title words that mark an ad as aimed at students. "intern" only counts on its own
# ("Product Designer Intern, Summer"), not as part of "intern rørlegger" or "internkontroll".
STUDENT_TITLE = re.compile(
    r"\bintern(s|ship|ships)?\b(?!\s+[a-zæøå])|summer\s*intern\w*|sommerintern\w*"
    r"|praktikant\w*|praksisplass\w*|trainee\w*|graduate\w*|sommerstudent\w*"
    r"|sommerjobb\w*\s+for\s+studenter|student(assistent|medarbeider|stilling|jobb)\w*"
    r"|ved\s+siden\s+av\s+studi\w*|\bstudent(er|ene)?\b",
    re.I,
)
# Senior or permanent professional roles that only mention students or "intern..." in passing.
SENIOR = re.compile(r"\b(\w*seniorrådgiver|universitetslektor|førstekonsulent|daglig\s+leder|professor)\b", re.I)

KIND_INTERNSHIP = re.compile(r"\bintern(s|ship|ships)?\b|sommerintern|praktikant|praksisplass|sommerstudent|summer", re.I)
KIND_TRAINEE = re.compile(r"trainee|graduate", re.I)

FIELD = {
    "Kontor og økonomi": "business", "Salg og service": "business",
    "IT": "tech",
    "Bygg og anlegg": "teknikk", "Håndverkere": "teknikk", "Industri og produksjon": "teknikk",
    "Natur og miljø": "teknikk", "Ingeniør": "teknikk",
    "Helse og sosial": "helse",
}


def title_looks_student(title):
    """Cheap check on the feed title, before downloading the full ad."""
    return bool(STUDENT_TITLE.search(title or "")) and not SENIOR.search(title or "")


def is_student_job(ad):
    return title_looks_student(ad.get("title")) and not hard_requirement(ad)


def student_kind(ad):
    title = ad.get("title") or ""
    if KIND_TRAINEE.search(title):
        return "trainee"
    if KIND_INTERNSHIP.search(title):
        return "internship"
    return "studentjobb"


def student_field(ad):
    occ = (ad.get("occupationCategories") or [{}])[0]
    return FIELD.get(occ.get("level1") or "", "annet")


def to_student(ad):
    job = to_job(ad)
    job["short"] = short_title({"title": ad.get("title")})
    job["kind"] = student_kind(ad)
    job["field"] = student_field(ad)
    job["sector"] = (ad.get("sector") or "").lower()
    return job


def plan_student_events(latest, fetched):
    """Same shape as nav.plan_events, but for student ads anywhere in Norway."""
    events, failed = [], 0
    for uuid, it in latest.items():
        fe = it["_feed_entry"]
        if fe["status"] != "ACTIVE" or not title_looks_student(fe.get("title")):
            events.append({"uuid": uuid, "status": "INACTIVE", "ad": None})
        elif fetched.get(uuid):
            events.append({"uuid": uuid, "status": "ACTIVE", "ad": fetched[uuid]})
        else:
            failed += 1
    return events, failed


def build_students(state, today):
    from ungjobb import store
    jobs = [to_student(ad) for uuid, ad in state.items()
            if uuid not in store.EXCLUDED and is_student_job(ad) and not store._expired(ad, today)]
    return sorted(jobs, key=lambda j: j["published"], reverse=True)
