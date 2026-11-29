# V9 planning and progress update

- Current scheduling rule: 1.4. Rules 1.0–1.3 remain available to replay retained snapshots.
- The scheduler checks the shared deadline feasibility forecast before displacing exam work with a preferred course. It ranks exam candidates by preferred course, cumulative deadline pressure, partial work and natural lecture order. The fallback remains earliest-deadline scheduling when alternatives cannot preserve forecast gaps.
- Existing minute limits now charge missing duration estimates at 60 minutes per whole lecture. Known page-based work is charged by the page interval. Real minutes already recorded today are deducted; missing actual times use known estimates, or the same 60-minute fallback.
- The risk formula retains its weights; isolated exam capacity now respects minute limits so that time limitations are not incorrectly counted as course competition.
- Recovery and What If support changes to existing minute limits. Preview remains read-only, and applying a scenario requires a valid signed preview. Recovery checks alternative exam gaps and searches a bounded set of adjustments.
- Daily targets are updated after explicit plan revisions; automatic replans preserve today's target for fair performance comparison after study begins. Earlier days are not rewritten.
- Exact page counts in new study sessions are retained even when integer progress does not change. Existing percentage-based aggregates remain integer percentage equivalents. Old sessions are not fabricated or deleted.
- The visible plan history panel is removed. The existing limit of five technical snapshots and old authenticated links remain for compatibility; actual study history and saved exam analysis history are unchanged.
- Same-day exam preparation remains excluded: daily availability does not specify hours of day, so the planner does not assume time before an afternoon exam. Forecast horizon remains at most 366 days, with an explicit notice for later exams. These are deliberate conservative policies, not an exact calendar-time optimizer.

## Upgrade
Back up the existing project and SQLite database first. Overlay the source archive onto the existing project, preserving `.env`, `.venv`, `.git` and `db.sqlite3`. Run `python manage.py migrate` (the new progress migration adds nullable page metadata and permits zero integer percentage units for a real page session), `python manage.py check`, `python manage.py makemigrations --check --dry-run`, and `python manage.py test`. Then collect static files, start the server and regenerate the plan.

## Verification
47 standalone unit tests were run successfully. 500 seeded generated plans were checked for capacity, minute limits, page interval continuity, exam-day exclusion and workload conservation. Python syntax and Turkish translation catalog were checked. The full Django test suite could not run in the build environment because Django was unavailable and installation did not succeed. There are 124 test methods in the source tree, including unexecuted Django integration tests. No claim of global scheduling optimality or full Django verification is made.
