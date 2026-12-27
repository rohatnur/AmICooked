# AmICooked — Academic Survival Application

A bilingual, individual Django project for university students. AmICooked helps students organize courses, lecture notes, exam dates, preparation progress and study capacity. It uses deterministic planning and risk rules (not an AI model, a predicted grade or a paid API). Humorous feedback is optional to act on: students stay in control of their plans.

**Live application:** https://am-i-cooked.me  
**Repository:** https://github.com/rohatnur/AmICooked

## Architecture

```mermaid
flowchart LR
    U["Browser<br/>HTML · CSS · JavaScript"]
    R["Render<br/>Gunicorn / WSGI"]
    D["Python / Django<br/>URLs · Views · Forms<br/>Templates · Authentication"]
    A["Modular Applications<br/>Business Logic · Risk · Planning"]
    O["Django Models / ORM<br/>Transactions"]
    N[("Neon<br/>PostgreSQL")]

    U <-->|HTTPS| R
    R <--> D
    D <--> A
    A <--> O
    O <--> N

    DNS["Namecheap / DNS"] -.-> R
    G["Git / GitHub"] -. Deployment .-> R
    D --> W["WhiteNoise<br/>Static Assets"]
    A --> B["Brevo<br/>Email Service"]
    E["Environment Variables"] -.-> D
    D --> S["Security & Safety<br/>Validation · Rollback · Logging"]
```

The custom domain is registered with Namecheap and points to Render. Neon stores persistent PostgreSQL records; local development defaults to SQLite. Django renders HTML and validates server-side form submissions. This is a server-rendered application, not a public REST API. See [data model and request flows](docs/ARCHITECTURE.md) for table relationships and route contracts.

| Module | Responsibility |
|---|---|
| accounts | Registration, Django authentication, language, email-confirmed password change and deletion |
| courses / exams | User-owned courses and lecture notes; progress, exam scope and dates |
| planner | Availability, overrides, pure allocation, atomic saved plans and task completion |
| analysis / simulation | Rule-based preparation risk, recovery options, separate preview/apply |
| progress / achievements / humor | Study records, estimate comparisons, badges and bilingual humor |
| dashboard / templates / static | Overview, presentation, forms, responsive design |
| config/safety.py | Transaction boundary, database failure handling, redacted diagnostic logs, error pages |

## Install / update (Windows)

For an **existing repository**, back up the folder including your local database. Copy the updated source ZIP into the repository root (where `manage.py` is), overwriting matching source files. Keep your existing `.git`, `.env`, `.venv`, and local database. Never copy private credentials into a submission archive.

For a **new installation**:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Set the generated `SECRET_KEY` in your local `.env`. Do not commit secrets. For local tests use the isolated SQLite settings (not the live Neon database):

```powershell
python manage.py check --settings=config.settings_test
python manage.py makemigrations --check --dry-run --settings=config.settings_test
python manage.py test --settings=config.settings_test
```

To start a local application, ensure the .env DATABASE_URL is either omitted (SQLite) or points to a separate development database, then run:

```powershell
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/. Use a new test account. The project does not insert sample courses or fake accounts. The new check constraints enforce valid study progress, page counts and availability. They do not intentionally replace existing study records. Back up the production database before deploying migrations; validation can reject previously inconsistent rows.

## Core workflow

1. Create an account and enter your own courses, notes and optional page / time estimates.
2. Add future exams; select notes from that course (empty selection includes all course notes).
3. Set repeating weekday capacity and optional daily minutes; special-date overrides take precedence.
4. Generate the shared study plan. The next seven days are shown; the engine forecasts up to 366 days. Mark tasks complete or update progress directly. A note shared by multiple exams is not duplicated.
5. View preparation risk: unmet study work and limited capacity, not a grade prediction.
6. Compare a What If? scenario. A signed preview token protects the explicitly confirmed apply step. No preview writes new availability overrides. Apply saves up to 14 days of date-specific changes.
7. Review Reality Check, estimated versus actual duration, achievements and retained plan versions. The planner does not prescribe breaks or sleep.

## Security, safety and ethics evidence

- **Input:** Forms validate numbers, dates, ownership and plain-text labels. ORM queries use typed/filter values rather than concatenated SQL; Django templates escape text by default. CSRF middleware protects POST forms.
- **Secrets:** Secret key, database URL and mail credentials come from environment variables. `.env` is ignored; use only the placeholder example for setup. Production DEBUG stays False.
- **Integrity:** Foreign keys, unique weekly/date goals, one active plan per user, and check constraints for progress/capacity. Services and atomic operation wrappers roll back dependent writes on database errors.
- **Safety:** `config/safety.py` catches database errors outside the transaction, logs only fixed operation and exception class, and returns a standalone HTTP 503/409 page. The page avoids session or auth queries.
- **Privacy:** Django salted password hashes, user-scoped querysets, masked email in navigation, HTTPS secure cookies, explicit account deletion. Application logging omits raw request data, URLs and tokens. See the in-app Privacy and recommendations page. This is not a claim that all database columns are encrypted at rest.
- **Ethics:** Transparent rule-based risk, no actual grade prediction, no demographic decision inputs, optional user-confirmed scenario changes.

Run the controlled failure demonstration against the isolated database:

```powershell
python manage.py test tests.test_trustworthy_engineering.TrustworthyEngineeringTests.test_weekly_capacity_rolls_back_after_failure --settings=config.settings_test -v 2
```

The test changes seven availability rows, forces a database error during plan generation, verifies all seven roll back, verifies a friendly 503 response and verifies a redacted error log. No production failure button or fault injection endpoint exists. See [live demo guide](docs/ENGINEERING_DEFENSE.md), [verification](docs/VERIFICATION_FINAL.md) and the revised technical report in `docs/`.

## Deployment

Render build command:

```sh
pip install -r requirements.txt && python manage.py collectstatic --noinput
```

Render start command (from `render.yaml`):

```sh
python manage.py migrate && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
```

Configure environment variables in Render: `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL` (Neon connection string), `ALLOWED_HOSTS` for approved custom hosts, `CSRF_TRUSTED_ORIGINS` including the HTTPS custom origin if needed, `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`. Never commit the actual values. The Render hostname is automatically accepted. The old onrender.com hostname can remain enabled. Gunicorn config suppresses raw URL/IP/referrer data in application access logs; other infrastructure logging and backup retention are governed by provider settings.

### Verified scope

The original local isolated regression suite passed 187 tests; Django checks and migration consistency passed. A production-settings smoke test on a separate local SQLite file verified fresh migrations, collected static logo, login/register/logout, authenticated pages, course persistence and availability writes. Real Neon and Brevo integration must be demonstrated on the deployed application with your own test account; local tests intentionally mock the email provider. See the verification file for the exact boundaries.

### Performance follow-up

The subsequent performance update passed 190 regression tests. See [performance verification](docs/PERFORMANCE_VERIFICATION.md) for query counts and the local test limits. No database migration is required.

## Email verification for new accounts

Use the same browser for registration and verification. Enter the eight-digit email code within ten minutes. Five incorrect submissions or expiry require a fresh registration. Resending after 60 seconds replaces the code. An account is created only after verification. Existing accounts keep working. Forgotten-password resets now redirect directly to login.

Production uses the existing Django email backend (Brevo on Render). For local development with DEBUG enabled and no external provider configured, the console backend prints email to the local terminal. Use synthetic data only. The dummy backend cannot complete signup. Keep the database session backend. Schedule Django clearsessions to remove expired sessions. The code lifetime and session retention period are separate. The per-recipient cooldown uses the configured Django cache and is process-local with LocMemCache.

Run python manage.py test --settings=config.settings_test for the isolated tests. Registration tests use the in-memory email outbox. Verify actual delivery separately on deployment.

## Final verification

On December 27, 2026, all 198 automated tests passed in 39.794 seconds using the isolated test settings.

- Verified code commit: `0df28d7`
- Django system check: No issues
- Test result: 198/198 passed
- Test database: Isolated SQLite
- Controlled transaction rollback and graceful error handling verified
- Input validation and ORM security regression tests passed

