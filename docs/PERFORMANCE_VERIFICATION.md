# Performance follow-up (26 December 2026)

Baseline: the deployed safety/documentation update (commit 57798bf).
Local isolated synthetic fixture: four courses, eight estimated 60-minute notes per course, exams in 4, 6, 8 and 16 days, two notes and 120 minutes per day. Django Client and SQLite in memory; no real users, live Neon, or network latency. Sequential single runs, not a statistical latency benchmark. Query counts include redirects where marked POST.

| Operation | SQL before | SQL after | Local seconds before | Local seconds after |
|---|---:|---:|---:|---:|
| generate | 104 | 47 | 0.216 | 0.093 |
| dashboard GET | 98 | 54 | 0.083 | 0.111 |
| planner GET | 75 | 29 | 0.045 | 0.032 |
| plan update POST | 179 | 76 | 0.218 | 0.121 |
| risk list GET | 80 | 12 | 0.034 | 0.010 |
| risk detail GET | 89 | 37 | 0.040 | 0.023 |
| course GET | 8 | 8 | 0.006 | 0.006 |
| risk gap detail GET | 1800 | 43 | 7.188 | 2.689 |
| routine update POST | 211 | 81 | 0.215 | 0.117 |
| what if POST | 116 | 49 | 0.247 | 0.134 |

The optimization shares request-local inputs, prefetches exam relationships, batches weekly availability updates, reuses intermediate deadline forecasts with bounded per-call caches, and computes the full recovery score only for a candidate that meets all gap requirements. No shared user cache, no schema changes, no changes to the rule version. 400 exact comparisons of task outputs on 100 seeded synthetic configurations across rule versions 1.3, 1.4, 1.5 and 1.6 matched the previous engine. The full regression suite (190 tests, including 3 new query-efficiency tests) passed; the migration dry run reported no changes.

The earlier technical report and 187-test results document the prior milestone; this file and performance-test-results.txt provide the follow-up evidence. Render/Neon live latency must be checked after deployment. Free-hosting idle wakeup is unchanged.

Run: python manage.py test --settings=config.settings_test
