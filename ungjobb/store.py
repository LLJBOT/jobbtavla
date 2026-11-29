"""Keep the set of live ads and turn them into the jobs.json the site reads."""
import json
import re
from datetime import date
from pathlib import Path

from ungjobb.classify import is_youth_fit, job_type, plain_text
from ungjobb.names import category, short_title

UNDER18 = re.compile(
    r"\b(fylt 1[3-7]|fra 1[3-7] år|1[3-7] år eller eldre|"
    r"(er du|du er|for deg|deg som er|søkere)( mellom)? 1[3-7]\s?(-|–|og|til)\s?(1[7-9]|2[0-3]) år)\b", re.I)


def apply_events(state, events):
    """events: [{"uuid", "status", "ad"}]. ACTIVE stores the ad, anything else removes it."""
    state = dict(state)
    for e in events:
        if e["status"] == "ACTIVE" and e.get("ad"):
            state[e["uuid"]] = e["ad"]
        else:
            state.pop(e["uuid"], None)
    return state


EN_WORDS = re.compile(r"\b(the|and|you|we|our|with|your|will|are|is|to|of)\b", re.I)
NO_WORDS = re.compile(r"\b(og|du|vi|med|som|har|til|er|det|en|i|på)\b", re.I)


def _lang(ad):
    text = f"{ad.get('title') or ''} {plain_text(ad.get('description'))}"[:2000]
    en, no = len(EN_WORDS.findall(text)), len(NO_WORDS.findall(text))
    return "en" if en >= 6 and en > no * 1.5 else "no"


# Phrases where English is an alternative to Norwegian (or is the only language asked for).
# "norsk OG engelsk" (both required) deliberately does not match.
ENGLISH_OK = re.compile(
    r"norsk\s*(eller|og\s*/\s*eller|/)\s*engelsk|engelsk\s*(eller|og\s*/\s*eller)\s*norsk"
    r"|\bevt\.?\s*(flytende\s+)?engelsk"
    r"|snakke\s+engelsk\s*\(og\s+gjerne\s+norsk"
    r"|engelsk\s+er\s+et\s+must"
    r"|(norwegian|scandinavian(\s+language)?)\s+(or|and\s*/\s*or)\s+english"
    r"|english\s+(or|and\s*/\s*or)\s+(a\s+)?(scandinavian|norwegian)"
    r"|english[- ]speaking\s+applicants\s+are\s+welcome",
    re.I)


def _english_ok(ad):
    return bool(ENGLISH_OK.search(plain_text(ad.get("description"))))


def _city(ad):
    locs = ad.get("workLocations") or []
    m = (locs[0].get("municipal") or locs[0].get("city") or "") if locs else ""
    return m.title()


def _area(ad):
    locs = ad.get("workLocations") or []
    city = (locs[0].get("city") or locs[0].get("municipal") or "") if locs else ""
    return city.title()


EMAIL = re.compile(r"\S+@\S+\.\w+")
PHONE = re.compile(r"(\+47\s?)?\b\d(?:\s?\d){7}\b")
PERCENT = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d+)?)(?:\s?%?\s?[-–]\s?(\d{1,3}))?\s?%")


def _summary(ad, limit=300):
    text = re.sub(r"\s+", " ", plain_text(ad.get("description"))).strip()
    text = PHONE.sub("", EMAIL.sub("", text))
    text = re.sub(r"\s+([.,!?])", r"\1", re.sub(r"\s{2,}", " ", text)).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return cut[:end + 1] if end > 60 else cut[:cut.rfind(" ")] + " …"


def _percent(text):
    m = PERCENT.search(text)
    if not m:
        return ""
    low = round(float(m.group(1).replace(",", ".")))
    high = int(m.group(2)) if m.group(2) else None
    if not 0 < low <= 100 or (high is not None and not low < high <= 100):
        return ""
    return f"{low}–{high} %" if high else f"{low} %"


def _details(ad):
    return {
        "summary": _summary(ad),
        "percent": _percent(f"{ad.get('title') or ''} {plain_text(ad.get('description'))}"),
        "engagement": ad.get("engagementtype") or "",
        "start": ad.get("starttime") or "",
        "positions": str(ad.get("positioncount") or ""),
    }


def to_job(ad):
    lang = _lang(ad)
    text = f"{ad.get('title') or ''} {plain_text(ad.get('description'))}"
    return {
        "id": ad["uuid"],
        "title": ad.get("title") or "",
        "short": short_title({"title": ad.get("title")} if lang == "en" else ad),
        "cat": category(ad),
        "employer": (ad.get("employer") or {}).get("name") or "",
        "area": _area(ad),
        "city": _city(ad),
        "lang": lang,
        "englishOk": lang == "en" or _english_ok(ad),
        "type": job_type(ad),
        "under18": bool(UNDER18.search(text)),
        "deadline": ad.get("applicationDue") or "",
        "published": ad.get("published") or "",
        "link": f"https://arbeidsplassen.nav.no/stillinger/stilling/{ad['uuid']}",
        "details": _details(ad),
    }


def _parse_date(value):
    """ISO (2026-11-20...) or Norwegian (20.11.2026). Anything else -> None."""
    value = (value or "").strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", value) or None
    if m:
        y, mo, d = m.groups()
    else:
        m = re.match(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", value)
        if not m:
            return None
        d, mo, y = m.groups()
    try:
        return date(int(y), int(mo), int(d))
    except ValueError:
        return None


def _expired(ad, today):
    """Hidden once the ad expires or its application deadline has passed."""
    for key in ("expires", "applicationDue"):
        when = _parse_date(ad.get(key))
        if when and when < today:
            return True
    return False


# Ads a person read and rejected (needs experience, licence, education, age 20+ ...)
# that the automatic rules can't reliably catch. uuid -> reason.
EXCLUDED = json.loads((Path(__file__).parent / "excluded.json").read_text())


def build_jobs(state, today):
    jobs = [to_job(ad) for uuid, ad in state.items()
            if uuid not in EXCLUDED and is_youth_fit(ad) and not _expired(ad, today)]
    return sorted(jobs, key=lambda j: j["published"], reverse=True)
