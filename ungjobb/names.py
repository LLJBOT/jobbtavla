"""Short, plain job names and broad categories for the site."""
import re

GENERIC = re.compile(r"^(medarbeider\w*|ansatt\w*|stilling|ledig stilling|assistent)$", re.I)

# NAV occupation (level2) -> the name a teenager would use.
LEVEL2_NAME = {
    "Salg, butikk- og varehandel": "Butikkmedarbeider",
    "Restaurant": "Restaurantmedarbeider",
    "Kokk og kjøkkenarbeid": "Kjøkkenmedarbeider",
    "Hjemmehjelper og personlig assistent": "Personlig assistent",
    "Barnehage- og skolefritidsassistenter": "Barnehage- og AKS-assistent",
    "Grunnskole": "Skoleassistent",
    "Renholdere og renovasjon": "Renholder",
    "Reiseliv, hotell og overnatting": "Vertskap og service",
    "Journalistikk, kommunikasjon og litteratur": "Journalistvikar",
    "Tog-, sporvogn- og vegtrafikk": "Sjåfør",
    "Lager og logistikk": "Lagermedarbeider",
    "Sport og idrett": "Instruktør",
    "Kundeservice": "Kundeservice",
}

# NAV level1 -> category id used by the site's tiles.
LEVEL1_GROUP = {
    "Salg og service": "butikk",
    "Reiseliv og mat": "mat",
    "Helse og sosial": "omsorg",
    "Utdanning": "barn",
    "Kultur og kreative yrker": "kultur",
}


def _occ(ad):
    occ = ad.get("occupationCategories") or []
    return occ[0] if occ else {}


def short_title(ad):
    jt = (ad.get("jobtitle") or "").strip()
    jt = re.split(r"\s+[-–|]\s+", jt)[0].strip()
    if jt and not GENERIC.match(jt) and len(jt) <= 40:
        return _cap(jt.lower() if jt.isupper() else jt)
    name = LEVEL2_NAME.get(_occ(ad).get("level2") or "")
    if name:
        return name
    title = (ad.get("title") or "").strip()
    m = re.search(r"\bsøker\s+(?:etter\s+)?(?:nye?\s+|en\s+|flere\s+)?(.+)", title, re.I)
    if m:
        title = m.group(1)
    cut = re.split(r"\s*[!?|–]\s*|\s+-\s+", title)[0].strip() or title
    if len(cut) > 45:
        cut = cut[:44].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
    return _cap(cut)


def _cap(text):
    return text[:1].upper() + text[1:]


def category(ad):
    return LEVEL1_GROUP.get(_occ(ad).get("level1") or "", "annet")
