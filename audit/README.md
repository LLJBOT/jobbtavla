# Weekly ad audit
A person (or a scheduled Claude run) reads every live ad that isn't yet in `approved.txt` or
`ungjobb/excluded.json`, using this standard:

Remove an ad if it REQUIRES something most 16–19-year-olds don't have: a driving licence, prior experience
in that line of work, specific education/study years or authorisation, a certificate they must already
hold, or a minimum age of 20+. Keep it if those things are "a plus", "ønskelig", "not a requirement",
or if it only asks for 18+ or finished upper secondary (vgs). Graduate trainee programmes may stay in the
Student tab.

- Rejected ads go in `ungjobb/excluded.json` (uuid -> short Norwegian reason).
- Approved ads are appended to `audit/approved.txt`.
- If several rejections share a pattern the rules in `ungjobb/classify.py` (`hard_requirement`) could
  catch, add a failing test first, then the rule.
