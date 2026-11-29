"""Decide whether a NAV ad suits a young person without formal qualifications."""
import html
import re

# Words in the TITLE that mean the job needs training or seniority.
TITLE_EXCLUDE = re.compile(
    r"\b(\w*leder|direktør|\w*sjef|\w*sykepleier\w*|\w*lege|\w*ingeniør|\w*rådgiver|"
    r"advokat\w*|\w*utvikler|\w*psykolog|\w*lærer|\w*lektor|\w*pedagog\w*|\w*montør|elektriker|"
    r"research\w*|kokk|\w*terapeuter|\w*markedsfører|radiolog\w*|\w*nemnd\w*|\w*medlem\w*|"
    r"\w*etterforsk\w*|taxi\w*|drosje\w*|lege\w*|\w*spesialist|onkolog|engineer|developer|consultant|"
    r"professor|\w*redaktør|\w*designer|\w*sekretær|"
    r"helsefagarbeider|vernepleier|miljøterapeut\w*|\w*terapeut|controller|"
    r"regnskapsfører|revisor|tannlege|farmasøyt|jurist|arkitekt|forsker)(e|er|ene)?\b",
    re.I,
)
# Phrases in the TEXT that mean formal qualifications are required.
TEXT_EXCLUDE = re.compile(
    r"\b(fagbrev|autorisasjon|mastergrad|bachelorgrad|høyere utdanning|"
    r"relevant utdanning|fullført utdanning|doktorgrad)\b",
    re.I,
)
# Positive signals. Deliberately NOT "helg" or "vgs" (VG newspaper, nurse rotas).
SIGNALS = {
    "ekstrahjelp": re.compile(r"\b(ekstrahjelp\w*|tilkallingshjelp)\b", re.I),
    "vikar": re.compile(r"\b(tilkallingsvikar\w*|tilkalling)\b", re.I),
    "sommerjobb": re.compile(r"\b(sommerjobb\w*|sommervikar\w*|feriejobb\w*|sommar\w*)\b", re.I),
    "deltid": re.compile(r"\b(deltid\w*|student\w*|\d{1,2}\s?%\s?stilling)\b", re.I),
}


def plain_text(raw_html):
    if not raw_html:
        return ""
    return html.unescape(re.sub(r"<[^>]+>", " ", raw_html))


def _text(ad):
    return f"{ad.get('title') or ''} {plain_text(ad.get('description'))}"


def job_type(ad):
    """One of: sommerjobb, ekstrahjelp, vikar, deltid, heltid."""
    title = ad.get("title") or ""
    text = _text(ad)
    if (ad.get("engagementtype") == "Feriejobb"
            or SIGNALS["sommerjobb"].search(title)):
        return "sommerjobb"
    for kind in ("ekstrahjelp", "vikar"):
        if SIGNALS[kind].search(title):
            return kind
    if ad.get("extent") == "Deltid":
        return "deltid"
    # In the body text only strong signals count: "student" or "60 % stilling"
    # appear in many full-time professional ads.
    for kind in ("ekstrahjelp", "vikar"):
        if SIGNALS[kind].search(text):
            return kind
    return "heltid"


LICENCE_JOBS = re.compile(r"\b(taxi\w*|drosje\w*)\b", re.I)

# NAV occupation groups (level2) that always need professional training.
LEVEL2_EXCLUDE = {"Lege", "Sykepleier", "Psykolog", "Tannhelse", "Universitet og høgskole",
                  "Andre ingeniører", "Ingeniør og IT", "Jus", "Spesialsykepleier"}


def is_youth_fit(ad):
    title = ad.get("title") or ""
    occ = (ad.get("occupationCategories") or [{}])[0]
    if occ.get("level2") in LEVEL2_EXCLUDE:
        return False
    if TITLE_EXCLUDE.search(title) or TEXT_EXCLUDE.search(_text(ad)):
        return False
    # NAV's own short job title is broad ("skiftledere", "pedagogisk medarbeider"),
    # so only check it for jobs that need a licence young people don't have.
    if LICENCE_JOBS.search(ad.get("jobtitle") or ""):
        return False
    return job_type(ad) != "heltid"
