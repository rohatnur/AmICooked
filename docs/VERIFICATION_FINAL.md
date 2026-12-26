# Final verification and rubric evidence

Base revision 5a40efc with signup and reset updates. The earlier safety update was committed as 57798bf. See PERFORMANCE_VERIFICATION.md for the follow-up measurements.

## Executed locally

| Check | Result |
|---|---|
| Original regression suite after transaction wrapper update | 178 passed |
| Added trustworthy-engineering tests | 9 passed |
| Safety milestone | 187 passed; 0 failures |
| Performance follow-up | 3 additional tests, 190 passed in total |
| Email verification and direct reset redirect | 196 tests total, including six new registration cases |
| Django system check | No issues |
| Migration consistency | No changes detected |
| Fresh database migration | Successful, local SQLite |
| Static collection with production settings | Successful; hashed logo HTTP 200 |
| Prior smoke test before signup changes, isolated SQLite | HTTP 200 public/home/privacy/register/login/planner pages; confirmed registration, course creation persisted, availability save, logout and login with expected redirects and CSRF enforced |

No actual email or Neon records were used. The isolated test settings force in-memory SQLite and fake email; existing Brevo-specific regression tests mock HTTPS transport. The production smoke used a separate disposable SQLite database, not the hosted database. For a real PostgreSQL/Brevo demonstration, verify the deployed app with a separate demo account before recording.

## New defense tests (tests/test_trustworthy_engineering.py)

- Controlled failure after all seven weekly rows were tentatively changed; asserts restoration of all values, 503 UI, a safe ERROR log and no raw exception/PII.
- Course deletion followed by a derived-plan error; course and lecture survive rollback.
- Plain text form validation, punctuation stored via normal ORM parameters.
- Invalid progress input rejected, direct invalid model update fails DB CHECK.
- Capacity bounds and duplicate weekday prevented by database constraints.
- Account email masked, password hashed, another user's course inaccessible.
- Public privacy page explains recommendation limits.
- Simulated language database failure produces graceful response.
- Missing CSRF token rejected and no course saved.

Actual isolated controlled test output:
```
SAFETY DEMO: seven tentative updates -> controlled DB failure -> all seven rolled back; HTTP 503 graceful page; safe ERROR log
ERROR:amicooked.safety:operation=planner.views.availability error=DatabaseError outcome=transaction_failed
```

## Rubric traceability

| Category | Points | Evidence | Still required |
|---|---:|---|---|
| Modularity | 15 | README architecture, separated forms/views/services/engine/models/templates/static | Explain real design |
| Git commit / ownership | 10 | Existing real repository and commit history; performance update committed as a5abf6f | Review and explain changes; no fabricated history |
| Technical report | 10 | Revised report, architecture/ERD, requirements, risk and test documentation | Review your name, evidence, and final report; submit PDF |
| Functional completeness | 20 | 196 tests and earlier isolated smoke | Repeat full core flows live after deployment |
| DB integrity / consistency | 10 | ORM FK and unique constraints, new validation checks, atomic writes, authorization and regression tests | Verify Neon records with demo user; code uses server-rendered forms |
| Input + secret isolation | 8 | Plain label/typed forms, ORM, autoescape, CSRF, env config, ignore rules | Demonstrate form validation; inspect own git for secrets |
| Safety | 7 | Atomic operations and controlled rollback/503/log test, failure pages, provider errors | Run controlled isolated test on camera; do not disrupt production |
| PII / ethics | 5 | Masked email, password hashing, scoped data, safe logs, deletion confirmation, privacy page | Explain provider boundaries and non-grade recommendations |
| Presentation | 5 | 20-minute outline | Record and submit actual video |
| Technical mastery | 10 | Code and review guide | Answer Q&A personally |

## Remaining limitations and deployment checks

- Existing database rows must satisfy new CHECK constraints. Back up persistent data before migrations; if deployment reports a constraint failure, inspect the affected records rather than deleting them or disabling checks.
- PostgreSQL-specific concurrency is not verified by SQLite tests. The application uses real ORM transactions and row locks on supported PostgreSQL connections. Check core flows on a dedicated demo account; do not run isolated regression tests on live data.
- Registration normalizes and checks duplicate email through the validated form. Since Django's default user model does not impose a DB-level unique email constraint, concurrent duplicate registration remains a limitation.
- Stored account email is required for notifications; it is masked in the normal UI and access-controlled, not claimed to be encrypted in every database column. Infrastructure logs/backups depend on provider settings.
- Development console email may print test email links; never use real accounts or production data in development screenshots. Production DEBUG must be false.
- An unavailable database can prevent login/session operations. The safe failure page does not require DB context; it does not promise success or hide uncertainty about network-level commit failures.
- This is not a formal security certification or guaranteed grade.
