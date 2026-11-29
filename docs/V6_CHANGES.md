# V6 final review candidate

- Unified planner, no redundant task filters; task labels remain. Daily workload shown in note equivalents. All active tasks can be completed in the planner, including early completion; earlier portions of the same note must be finished first. Actual work is recorded today, then the shared plan is recalculated.
- Planning rules 1.1 prioritize partially completed notes among comparable priorities and reserve normal work only when urgent work can fit. Historical scenario replay retains the old 1.0 allocator. Risk scoring formula is unchanged.
- Five most recent plans retained per user upon generation. Actual study sessions and daily goals are already independent tables; no migration is required. Today’s completed work is shown from sessions rather than old plan tasks.
- Weekly routine and special dates consolidated into one dialog with a direct-page fallback. Course exam sections collapsed by default. Risk gap displayed as notes, not internal units. Redundant risk disclaimers removed.
- More contextual humor, header language and theme controls, account menu and authenticated password change. Existing profile URL remains available for compatibility.
- 74 prior test methods retained; 8 added (82 expected). Pure Python tests: 20 passed. Python syntax and JavaScript syntax checked. Full Django tests and live UI checks required on local computer; Django unavailable in build environment.

Before using: back up local database and project. Copy source files over existing project without deleting `.env`, `.venv`, `.git` or `db.sqlite3`. Run `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`, then `python manage.py collectstatic --noinput` and `python manage.py runserver`. Do not push until verification is complete.
