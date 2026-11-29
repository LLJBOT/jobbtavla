# Youth jobs Oslo — design (approved 2026-11-28)

## Why
Young people in Oslo (18+ and russ under 18) don't know where to look for part-time,
summer and extra-help jobs. Jobs are scattered across NAV, Finn, Facebook groups.
Weekend goal: learn Claude Code + ship a working first version; scale later if it has legs.

## Goals
- One page listing Oslo jobs young people can actually get, newest first.
- Filters: job type (deltid / sommerjobb / ekstrahjelp), "Under 18 OK", area of Oslo.
- Each card: title, employer, area, deadline, link to original NAV ad.
- Button linking out to a pre-filtered Finn search (link only).
- Norwegian UI.

## Change after data test (2026-11-28, approved)
NAV sample: 85 unique Oslo ads in ~2 days, ~10 youth-fit, zero mentioning ages 16–17.
- 18+ section: automatic NAV feed, filtered smartly (drop ads needing fagbrev/autorisasjon/
  higher education or leadership; favour deltid, ekstrahjelp, vikar/tilkalling, sommer/feriejobb).
  Keyword matching must use whole words and avoid traps ("vgs" = VG newspaper, "helg" in nurse ads).
- Under-18 section: hand-curated list of Oslo employers that hire 16–17-year-olds (each verified
  with a source link) + short tips. Not an empty filter.
- Feed repeats entries: dedupe by uuid; drop INACTIVE.

## Non-goals (v1)
- Accounts, saved jobs, employer posting, marketplace features.
- Scraping Finn (their terms forbid systematic collection without written permission).

## Approach (picked: A)
- A. Static site + daily script pulling NAV pam-stilling-feed → jobs.json. **Picked**: cheap, robust, weekend-sized.
- B. Live API calls per visit — rejected: feed is a bulk change-feed, needs a server to hold the token.
- C. Full app with accounts — rejected for v1, too big.

## Constraints
- NAV feed is CC BY 4.0: credit NAV; drop inactive ads (don't show contact info for them).
- Under-18 tag is keyword-based and will be imperfect; label it as a guide.

## Left to the builder
- Exact keyword lists for youth-fit and under-18, Oslo area mapping, styling, name.

## v2: cities + English (approved 2026-11-29)
- Cities: Oslo, Bergen, Trondheim (largest by live NAV ads over 6 weeks: 1224 / 549 / 341; Stavanger+Sandnes ~339 is next).
  Picker on the header sheet, remembered per browser. Each job carries `city`. Daily run fetches all three.
- Finn links per city (user-verified): Oslo location=1.20001.20061, Bergen 2.20001.22046.20220, Trondheim 2.20001.20016.20318, all extent=3942.
- Under-18 list: entries tagged `city` ("Oslo" or "alle"); national chains show everywhere, Oslo-only entries only in Oslo,
  Bergen/Trondheim get a "local list coming" line. English text fields per entry.
- English mode: "English" switch translates the whole UI. Each job carries `lang` ("en"/"no", detected from the ad text).
  English mode defaults to English-language ads, with a toggle to also show Norwegian ads, because English youth ads are few (~4 in Oslo).
- Later (separate design): student tab with internships from NAV + hand-researched company programmes.

## v3: Student tab (approved 2026-11-29)
- Tabs "Ungdom" / "Student" on the header sheet.
- Student board: NAV ads anywhere in Norway whose title marks them as internship, trainee/graduate or student job
  (ungjobb/student.py), with kind and field (business, IT, teknikk, helse, annet) and a city picker incl. "Hele Norge".
  Pre-filtered on the feed title so the national scan stays cheap; senior roles and "intern-kontroll/-asjonal" noise excluded.
- Directory sheet (site/data/programs.json): 14 recurring internship programmes, each with application window,
  who can apply and a verified source. Only a round confirmed open gets a deadline date; others say "usually …".
  Review yearly (August).

## v4 – Full audit of every ad (29 Nov 2026)
Every live ad (322 youth, 66 student) was read in full. An ad is removed when it *requires* something most
16–19-year-olds don't have: a driving licence, prior experience in that line of work, specific education or
study years, authorisation, or a minimum age of 20+. "A plus / not a requirement" wording keeps an ad.
- `classify.hard_requirement()` catches the patterns automatically (licence, age 20+, required experience),
  sentence by sentence, so future ads are filtered the same way.
- `ungjobb/excluded.json` lists ads a person rejected that the rules can't judge (uuid -> reason).
- The publish guard refuses big drops versus the live site; a deliberate drop needs a manual run with
  `allow_drop` ticked.
