# AmICooked — academic survival planner

AmICooked is a modular Django web application for planning normal study and exam preparation. It has no paid AI API, no default student courses and no model training. Users add their own courses and lectures. The application uses one shared study plan, risk analysis, scenario comparison, progress records, badges and bilingual rule-based humor.

## Install / update on Windows (existing project)

1. Make a backup of the existing `AmICooked` folder, including the local database. Keep your existing `.git`, `.env`, `.venv`, and `db.sqlite3` files. Do **not** overwrite them with another user's files.
2. Extract this ZIP into a temporary folder and copy its contents into the existing project folder (the folder containing `manage.py`), replacing matching source files. Do not delete the existing Git repository. This ZIP intentionally excludes private local files and test data.
3. In VS Code open the existing project folder and start PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test
python manage.py runserver
```

Open http://127.0.0.1:8000/ . Existing test accounts and courses remain in the original local database. The new migrations add tables/fields. No fake sample accounts or default courses are inserted.

### New installation (if not using your existing folder)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Replace the placeholder `SECRET_KEY` in `.env` with the generated key; do not share it or commit it. Keep `DEBUG=True` for local testing. Run the check, migration, tests and server commands above. Optionally create a **new** local administrator with `python manage.py createsuperuser`.

## Using the application

- Register or sign in. Add courses and lecture names under **My Courses**. Page count is optional; if given, completed pages determine the percentage. Estimated study minutes are optional too.
- Add exams and select their lecture notes. An empty selection means all notes in that course. A note shared by more than one exam is not duplicated in the planner.
- Open **Study Planner → Set capacity**. Save each weekday's lecture limit (0 = off day). Optional minutes further limit known-duration work. Use special dates to override only one date; deleting an override restores the weekly pattern. There are no default student courses.
- The shared plan shows the next seven days and recalculates future work when study inputs change. Mark today's tasks complete or update note progress directly. Completed tasks are not counted twice. Task history is retained as plan versions. Past tasks are not automatically marked complete. The engine projects at most 366 days ahead.
- **Am I Cooked?** shows preparation risk and unscheduled notes, not a predicted exam grade. Save a risk snapshot with **Save analysis**. **What If?** compares alternative limits, a special date, and preferred course. Preview does not change real data. Apply saves date overrides for the next 14 days, not the repeating weekly pattern. Historical comparisons are read-only.
- **Reality Check** compares recorded progress with daily goals and optional actual minutes. Time estimates are never invented. A capacity suggestion is displayed after at least three past planned study days. **Achievements** awards badges from recorded progress and saved analyses; language preference can be changed with EN/TR or Profile.

## Modules

`accounts`: auth/profile/language; `courses`: courses and notes; `exams`: exam scope; `planner`: capacity, pure scheduler and plan versions; `analysis`: risk; `simulation`: read-only previews and approval; `progress`: study records and comparison; `achievements`: badge rules; `humor`: bilingual content; `dashboard`: overview. Templates, CSS and JS are separate. PostgreSQL is selected through `DATABASE_URL`; SQLite is used locally by default.

## Tests and verification

```powershell
python -m unittest discover -s tests -v
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The standalone algorithm tests do not require Django. The Django tests include existing Accounts/Courses tests and additional model, view, authorization, language, risk and planning checks. See `docs/VERIFICATION_TR.md` for the current verification status and manual screenshot checklist. Do not present unexecuted integration tests as passed.

## Render / Neon deployment

`render.yaml` defines a Python web service, dependency install, static collection, migrations and Gunicorn start. Connect the existing GitHub repository to Render. Create a PostgreSQL database in Neon, then supply its database URL as the secret `DATABASE_URL` environment variable on Render. Do not commit the URL. Set `DEBUG=False`, a generated `SECRET_KEY`, and use the Render hostname (automatically accepted). `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` can be set for extra domains. HTTPS and secure cookies are enabled in Render production. Free-plan availability and limits must be checked in the actual accounts.

For real password reset email, set `EMAIL_HOST`, `EMAIL_PORT` (default 587), `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and `DEFAULT_FROM_EMAIL` using an approved mail service. In local development reset emails go to the console. In production without mail credentials, email is not delivered; a mail service must be configured and tested before calling password recovery live-ready. SMTP network access depends on the host. Never share reset tokens or mail passwords.

Before final submission: test the actual deployed app with separate users, test database persistence, verify email, take screenshots, and update the academic reports using actual results. Deployment, PostgreSQL integration and real email delivery cannot be confirmed from a source-only ZIP.

## V3 usability update
Scenario comparison, optional actual study minutes at task completion, clearer Reality Check, badge progress, mobile navigation and localized countdowns. No schema changes. Run `python manage.py collectstatic --noinput` and `python manage.py test` after updating. The 16 standalone algorithm tests passed in the build environment; Django was unavailable there, so the expanded Django suite needs local verification. The previously verified source had 58 passing tests; three new integration tests were added.

## V4 workspace update
The uploaded V3 source is the base. All original files and 61 original test methods are retained. Models, migrations, planner allocation, risk evaluation, scenario logic and account views are unchanged. Seven additional tests cover bulk lectures, direct progress, ownership, dashboard task completion and course-context exam creation. The expected complete suite is 68 tests. The independent 16-test algorithm suite passed; Django integration tests are still pending locally.

The authenticated workspace uses grouped sidebar navigation, dashboard task completion, inline capacity controls, a compact calendar, course-related exams, bulk note entry, inline progress updates, scenario shortcuts and improved bilingual labels. Existing full edit forms remain available. No new migration or dependency is required for V4. After backup and copying, run `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`, and `python manage.py collectstatic --noinput`. See `docs/V4_UPDATE_TR.md`.
