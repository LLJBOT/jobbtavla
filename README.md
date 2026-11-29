# Jobbtavla – jobber for unge i Oslo

Youth-friendly part-time, extra-help, on-call and summer jobs in Oslo, Bergen and Trondheim (Norwegian and English), plus a student tab with internships, trainee programmes and student jobs from all of Norway and a directory of recurring internship programmes, pulled daily from
NAV's open job feed (arbeidsplassen.no, CC BY 4.0), plus a hand-checked list of places
that hire under-18s.

- `ungjobb/` – fetch (nav.py), filter (classify.py), names/categories (names.py), output (store.py)
- `site/` – the static website; `site/data/jobs.json` is regenerated every run
- `tests/` – `python -m pytest -q`
- `.github/workflows/update.yml` – runs every morning and republishes to GitHub Pages

Run locally: `python -m ungjobb.nav` then `python -m http.server -d site`.
