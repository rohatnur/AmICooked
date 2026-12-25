# Final presentation guide (20 minutes)

This guide supports the required individual recording. Record your own screen and webcam. The video and Q&A cannot be replaced by this document.

## 00:00–10:00 — Architecture and individual ownership

- 00:00–01:00: problem, target students, humorous/rule-based approach and limits.
- 01:00–03:00: README architecture diagram; browser, Django layers, ORM, Neon, Render and Brevo; explain why GitHub Pages is not the Django host.
- 03:00–05:00: ERD, relationships, ownership, unique constraints, database migrations.
- 05:00–08:00: open planner/engine.py and planner/services.py; explain capacity, note units, exam deadline and saved plan. Open analysis/services.py for scope and risk; no grade prediction.
- 08:00–10:00: show real Git log and repository history; explain your actual changes and technical decisions. Do not manufacture commits or claim unsupported authorship.

## 10:00–16:00 — Live software demonstration

Use a **new demo account**, with non-sensitive invented course names.
- 10:00–11:00: register/login and create two courses with a few notes.
- 11:00–12:00: set estimates; add two future exams; select notes.
- 12:00–13:00: set weekly capacity, generate plan and demonstrate a shortfall.
- 13:00–14:00: mark a task complete; observe note progression and historical record.
- 14:00–15:00: open risk analysis and What If; change a capacity in preview, compare, then explicitly apply if useful.
- 15:00–16:00: reload/sign out/in to show data persistence; show the related own test records in Neon or pgAdmin without exposing database URL, credentials or other users' records. Verify password email delivery separately beforehand.

## 16:00–20:00 — Trustworthy engineering (mandatory)

- 16:00–17:20 Security: enter a harmless label containing formatting tags, which the form rejects; then a normal name. Show `config/validation.py`, forms, ORM filters, template escaping, CSRF and masked Render variable names. Do not show real environment values. Do not send attack payloads to a production service.
- 17:20–18:50 Safety: in local terminal run the following command. It performs a real Django request inside a disposable test database, injects a database error after seven tentative writes, and verifies the stored values are unchanged. Show the log line and returned HTTP 503 page assertion; open `config/safety.py`/the test to explain the outer transaction + catch. Never drop the real Neon connection or add a live failure switch.

```powershell
$env:AMICOOKED_SAVE_DEMO = "1"
python manage.py test tests.test_trustworthy_engineering.TrustworthyEngineeringTests.test_weekly_capacity_rolls_back_after_failure --settings=config.settings_test -v 2
Invoke-Item .\demo-output\safety-failure.html
Remove-Item Env:AMICOOKED_SAVE_DEMO
```

The test output explicitly prints the rollback evidence. The optional environment flag saves the actual captured HTTP response body; opening it shows the user-facing page returned by the controlled real Django request, not a manually created screenshot. Show the standalone template and transaction code as well. A normal invalid form is also safely rejected in the actual user interface.

- 18:50–20:00 Ethics: show masked email, Django password hashing (never reveal real hashes/credentials), ownership checks, the Privacy and recommendations page, and account deletion confirmation. Explain the deterministic planner's limits and potential bias from inaccurate input, its transparent rules, and user choice.

## Submission checklist

- [ ] GitHub URL and complete README/diagrams
- [ ] Revised 15–20 page technical PDF reviewed, diagrams and true test evidence
- [ ] Actual live flows checked after deployment on a new account
- [ ] Own 20-minute maximum screen + webcam video recorded and uploaded unlisted / with required sharing permissions
- [ ] Submit links and report at least 24 hours before the scheduled session
- [ ] Understand the transaction boundaries, input validation, ownership queries, scheduler algorithms and limitations for Q&A
