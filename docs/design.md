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
