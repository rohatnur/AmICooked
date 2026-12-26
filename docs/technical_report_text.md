# AmICooked — Revised technical project report

*Software Engineering • Individual Project • Fall 2026*

| Project detail | Information |
|---|---|
| Student | Rohat Nur Uzan |
| Base revision | 5a40efc + email verification and reset updates |
| Department | Computer Engineering | Sivas University of Science and Technology |
| Repository | github.com/rohatnur/AmICooked |
| Live address | https://am-i-cooked.me |
| Report | Revised technical project report | 27 December 2026 |

### Executive summary

AmICooked is a student-focused planning web application that combines academic workload, study capacity, exam dates and recorded progress. It provides a preparation-risk score, a shared study plan, recovery options and bilingual humorous feedback. It aims to make decisions easier during a stressful exam period, not to predict exam performance.

### Implementation and evidence

The application uses Django with PostgreSQL, Render hosting, Neon database service and a Namecheap custom domain. The application includes explicit database failure handling, redacted error logging, input validation, database checks and privacy explanations while preserving the original application workflows.

| Local verification | Status |
|---|---|
| Full isolated test suite | 196 passed, zero failures |
| New trustworthy engineering tests | 9 passed |
| Production-style smoke | Passed with local SQLite; live integration remains separate |

Version a5abf6f reduces repeated database calls in planning, risk analysis and scenario comparisons. Only local benchmarks are reported.


## 1. Problem, scope and requirements

### Problem and intended users

University students often need to prepare for several courses and exams while balancing limited available time. They know the exam date, their lecture notes and approximate study capacity, but may not know whether all remaining work will fit. The system combines these inputs and makes unplanned work visible.

| Requirement | Expected behaviour |
|---|---|
| FR-01 Accounts | Register, authenticate, log out, recover/change password and request confirmed account deletion. |
| FR-02 Courses and notes | Create, edit and remove owned courses and notes; record estimated duration and progress. |
| FR-03 Exam scope | Add future exam dates and associate notes belonging to the selected course. |
| FR-04 Capacity and plan | Set seven weekday capacities and optional daily minutes; override a date; produce shared tasks. |
| FR-05 Progress | Mark a task complete or update note progress; maintain a history of sessions and plans. |
| FR-06 Risk and alternatives | Show unplanned workload, compare scenarios and explicitly apply accepted changes. |
| FR-07 Experience | Dashboard, bilingual labels, light/dark theme, optional humorous feedback and achievements. |

### Non-functional requirements

Protect each student's information from other accounts; validate data on the server; preserve consistent data after a failure; keep secrets outside source control; support a deployed HTTPS website; provide understandable guidance without coercion. The course requires code, documentation, a live demonstration, trustworthy engineering defense and individual technical explanation.

### Out of scope

The application does not train an AI model, read private grade records, guess which lecturer topics are important, prescribe sleep or breaks, or guarantee exam success. Students make all final decisions.


## 2. System architecture

AmICooked uses a server-rendered layered design. Each request passes through Django routing and middleware; forms and views validate user input, services coordinate business logic, and the ORM accesses the database. Presentation assets are separate from the algorithm.

*Figure 1. Request and infrastructure architecture; the custom domain routes through Render to Django.*

### Design decisions

Django provides authentication, CSRF handling, templates, forms and ORM transactions. PostgreSQL is the persistent production database. Neon is the managed database host; Render runs the application. WhiteNoise serves collected static assets. Brevo supplies transactional email over HTTPS. GitHub stores source and commit history.

### Separation of concerns

The planner engine accepts structured inputs and does not query the database or render UI. Services create inputs and persist plan versions; views handle HTTP navigation and forms. A common safety module keeps transaction and failure-response handling outside individual business algorithms.


## 3. Modules and request contracts

| Module / file | Responsibility |
|---|---|
| accounts / forms, views, deletion | Identity, language, privacy, confirmed email operations. |
| courses / exams | Owned academic data, forms, exam date/scope validation. |
| planner/engine.py | Deterministic task allocation with versioned rules. |
| planner/services.py | Database-backed plan generation, history and capacity. |
| analysis/services.py | Risk evaluation, real snapshots and recovery search. |
| simulation/views.py | Preview/apply workflow and signed input fingerprint. |
| progress/services.py | Study-session recording, estimate comparison. |
| achievements / humor | Badge updates and stable bilingual feedback. |
| config/safety.py | Transaction boundary, safe errors and sanitized logging. |

### HTTP request contracts

This is a server-rendered application, not a public REST API. GET renders pages; POST handles form submissions; successful writes generally redirect to the relevant page. Login and ownership checks restrict private objects. A missing/unauthorized object returns HTTP 404. Forms reject invalid fields; CSRF verification prevents untrusted form submissions.

| Example route | Operation |
|---|---|
| /courses/add/ | Create an owned course (POST). |
| /planner/availability/ | Edit capacity and request plan generation (POST). |
| /planner/task/<id>/complete/ | Complete an owned available task (POST). |
| /simulation/ | Compare alternatives; explicit apply (POST). |
| /accounts/privacy/ | Read the privacy and recommendation explanation (GET). |


## 4. Conceptual database design

The application separates accounts, academic records, planning records and historical progress. Foreign keys connect dependent records, and the exam-note relationship uses a many-to-many table generated by Django.

*Figure 2. Simplified domain entity overview. The lower boxes group additional user-owned tables; their exact relationships are listed on page 6 and in the README ER diagram.*

### Relationship design

One user may own many courses. A course may have many lecture notes and future exams. An exam can select zero or many notes; an empty selection means all notes in that course. A shared note is allocated once, even if it is associated with multiple exams. Form selection limits notes to the chosen course.

Each student can have several historical study plans but at most one active plan. Each plan contains dated tasks. The original lecture relation can be null if the lecture is removed; the stored labels retain history context. History belongs to the user.

### Deletion

Account deletion cascades through user-owned academic and historical records after explicit confirmation. Deleting a single note or exam can preserve historical labels while removing its foreign key. This supports history without retaining another user's records.


## 5. Relational integrity and schema

| Entity | Keys and important rules |
|---|---|
| User / Profile | Django user PK; username unique; profile one-to-one, preferred language. |
| Course / LectureNote | Owner/course FK; progress 0–100; positive estimate; valid page totals and completion. |
| Exam / exam-note join | Course FK; many-to-many notes through join table; selected notes validated against course. |
| WeeklyAvailability / DateOverride | Unique user+weekday / user+date; capacity 0–30; optional minutes 0–1440. |
| StudyPlan / PlanTask | User and plan FKs; conditional unique active plan per user; task targets and completion timestamps. |
| DailyGoal / StudySession | Unique goal per user/date; recorded work and optional time; nullable lecture reference. |
| Analysis | Owner and optional exam FK, score, breakdown and risk-rule version. |
| Achievement / UserAchievement | Unique badge key; unique user-badge pair. |

### New database constraints

Course migration 0004 adds CHECK constraints to lecture progress, valid page counts and optional positive estimated time. Planner migration 0003 enforces weekday/capacity and optional minute bounds for weekly and date-specific availability. These protect direct database-level writes as well as validated UI submissions.

### Existing data

Migrations are additive constraints, not destructive replacements of academic records. Previously inconsistent rows would cause validation to fail rather than silently discard data. Back up the production database and inspect any such migration error before release.


## 6. Study planning algorithm

### Input representation

One lecture note is represented by 100 work units. For a partially completed note, remaining units are 100 minus the recorded percentage. If pages are supplied, completed pages determine the percentage. Optional estimated minutes limit allocation for known-duration notes. Repeating weekday capacities and date overrides are resolved by the service.

### Allocation sequence (rule 1.6)

| Step | Behaviour |
|---|---|
| 1. Collect | Read the student's incomplete notes, future exam deadlines and available capacity. |
| 2. Resolve shared scope | Combine deadlines for each note; do not duplicate work for multiple exams. |
| 3. Allocate | Use deterministic balance/pacing and available distinct-note slots; apply time limits where available. |
| 4. Compare alternatives | If pacing leaves a horizon/deadline gap, compare the previous work-conserving rule and use it when it fits more or protects a note deadline better. |
| 5. Persist | Lock user, replace active plan in transaction, create visible tasks and goal data. |
| 6. Track | Use actual completed work; recalculate when input changes, with bounded history. |

### Boundaries and example

Visible tasks cover seven days; preview horizon is bounded at 366 days and exam-day preparation is excluded for that exam. If five unfinished notes require four hours each but only twelve study hours are available, the twenty-hour estimate cannot fit. The app must communicate remaining work, not invent additional capacity or claim full completion.

Users can amend estimates, capacity, scope or progress; alternative plans are advisory. Actual exams can differ from the study assumptions.


## 7. Risk analysis and what-if scenarios

### Risk rule 3.0

Let N be the number of lecture notes in the exam scope, R the remaining work units, A the assigned units before the deadline, and G = max(0, R - A). Incomplete workload P = R/N. Compute available work in isolation I = max(A, min(R, free units)); competition C = 100 × (I - A)/R when R > 0, otherwise zero.

The score is the greater of a shortfall floor and round(0.30P + 0.60(G/N) + 0.10C). The floor is min(100, 50 + ceil(G/N)) if there is an unplanned gap; otherwise it is zero. The score is 0–100 for an available scope, not an exam grade or probability. An empty scope and past exam have no current score.

### Scenario preview

A user can change proposed capacity or time, choose a course preference, and explore a special date. The preview compares old and proposed work across exams without changing real capacity settings. On explicit apply, a signed, expiring token checks that the proposal still matches the user and input fingerprint.

### Recovery limitations

The recovery helper searches bounded changes during the next fourteen days and can offer a change only when modeled shortfall improves without increasing other exam gaps. Users can decline a suggestion. Results depend on their workload and capacity data, not on course difficulty or demographic characteristics.

### Risk history

Real changed scores are recorded with rule version and breakdown. Hypothetical scores are not written as real analyses. This makes historical comparisons interpretable when allocation logic changes.


## 8. User interface and workflow

| Interaction | Data / feedback |
|---|---|
| Register and sign in | Verify an eight-digit code in the same browser before creating the account. The code expires in ten minutes. Five incorrect entries end the attempt. |
| Manage courses | Add notes individually or in bulk; optional page and time estimates. |
| Enter exams | Future dates and selected notes; user-scoped course choices. |
| Manage study capacity | Weekday limits, optional minutes, date overrides; preview seven-day calendar. |
| Complete a task | Validate active task and user ownership; record study session and progress. |
| Review risk and scenarios | Show workload gap, explanatory score, and explicit preview/apply. |
| Review progress | Actual duration versus estimate when both exist; optional achievements. |
| Account controls | Privacy page, masked email, password change and email-confirmed deletion. |

### Accessibility and language

The UI supports Turkish and English and responsive navigation. It uses text labels in addition to visual styles. Error screens provide plain-language feedback and a clear return link. The logo and browser favicon use the same static asset and the production static manifest.

### UI and data consistency

Validated POST requests persist through the ORM; successful operations redirect to a page reflecting the saved data. A completed or stale plan task is checked before updating progress. Other users' records are not offered in selection fields or retrieved by direct object lookup. Read-only preview never asserts that a proposed plan has been saved.


## 9. Trustworthy engineering: safety

### Transaction boundary

Related writes such as weekly availability plus plan regeneration, progress plus study sessions, and deletion plus derived records must be consistent. config/safety.py provides atomic_operation around the operation. DatabaseError is caught outside transaction.atomic(), after Django has unwound the transaction.

*Figure 3. Controlled failure sequence used for the regression/defense demonstration.*

### Error handling and logs

The test forces a database failure after seven tentative weekly updates. The transaction rolls back, HTTP 503 is returned, and a log records the fixed operation name and exception class. Database integrity errors return HTTP 409. The error template is standalone and does not require session or authentication context.

Raw exceptions, form values, credentials, URL tokens and email addresses are not included in the project's safety logs. Unexpected errors have a generic 500 page; the diagnostic log filter removes raw request information. Recovery messages ask users to check current data before retrying rather than inventing a successful commit.


## 10. Security: input and secret isolation

| Control | Implementation and evidence |
|---|---|
| Plain-text fields | config/validation.py and course/exam forms reject HTML formatting in names and control characters. |
| Typed fields | Django forms validate numeric ranges, future exam dates, course scope and date overrides. |
| SQL handling | Django ORM filter/update/create calls, no concatenated user SQL. |
| Output safety | Django default escaped template variables; no raw user-label HTML rendering. |
| CSRF | Django CsrfViewMiddleware, form tokens and safe 403 view. |
| Object authorization | login_required and owner-scoped querysets; tests verify 404 for another user's course. |
| Secrets | Environment-provided SECRET_KEY, DATABASE_URL and Brevo values; .env ignored. Production DEBUG=False. |

### Safe demonstration

In a new test account, submit a harmless name containing markup formatting. The form rejects the label; then submit a legitimate plain name. Explain that bound ORM parameters and escaped template output are separate protections. Show only the names of environment variables in Render, never their values.

### Scope

The controls are practical software engineering safeguards, not an external penetration test or formal certification. Use isolated test data for demonstrations and avoid exposing tokens, account information or credentials in screenshots.


## 11. Ethics and personal information

### Data minimization

The app needs an account name, email and a password hash for account management; it stores the academic data and progress that the user enters. It does not ingest lecture-note file contents, actual exam grades or demographic characteristics as scheduling inputs. Access to private records is scoped to the owner.

| Privacy practice | Implementation |
|---|---|
| Passwords | Django salted password hashing, authentication checks, confirmed password change. |
| Email | Account navigation displays masked email; address is used for configured transactional email. |
| Transport | HTTPS custom domain and secure session/CSRF cookies in production. |
| Account deletion | Password plus signed email link and final POST; associated owned records cascade. |
| Logs | Fixed operation/exception class; raw request URLs and form information are not included in application safety logs. |
| Transparency | Public Privacy and recommendations screen explains data use, restrictions and choices. |

### Non-maleficence and bias

Preparation risk is a planning indicator, not a claim that a student will fail. Results depend on user-entered estimates and the selected scope; inaccurate estimates can disadvantage students with irregular capacity or different study styles. Demographic attributes are not rule inputs. Students can change estimates and decline a scenario. No forced plan, payment or misleading consent pattern is needed.

Masked UI values and password hashing do not establish that every stored database column is encrypted at rest. Account erasure applies to application records; provider backups and retention remain subject to their policies.


## 12. Deployment and operations

| Component | Role |
|---|---|
| Git / GitHub | Individual source ownership, commit history and review; repository main branch. |
| Namecheap | am-i-cooked.me registration; DNS root A and www CNAME point to Render. |
| Render / Gunicorn | Runs the Django process; build collects static files; start applies migrations. |
| Neon PostgreSQL | Persistent relational database used by deployed service. |
| WhiteNoise | Static files including hashed stylesheet and logo assets. |
| Brevo | Transactional account emails over HTTPS; provider errors handled without showing secrets. |

### Configuration

Render provides environment variables including SECRET_KEY, DATABASE_URL, DEBUG=False, allowed hostnames and mail-provider credentials. The custom HTTPS origin can be configured in CSRF_TRUSTED_ORIGINS. Do not commit .env or copy production credentials to a report. The logo uses the existing static/images/logo.svg path.

### Deployment procedure

Back up persistent data before migrations. Overlay the tested source update into the existing repository, keep Git history and local configuration, run isolated regression tests, review changes, commit and push. Render rebuilds static files, migrates relationships and starts the service. Verify fresh deployment status, HTTPS, login and authenticated writes.

### Operations

Check safe logs on Render when a request fails. Do not enable DEBUG publicly. A failed migration should be investigated using valid data and a backup rather than disabling constraints or overwriting database records.


## 13. Tests and observed results

| Executed check | Actual result |
|---|---|
| Baseline regression after safety wrapper | 178 passed. |
| New trustworthy-engineering tests | 9 passed. |
| Email verification | Six new tests plus updated registration and reset flows. Email delivery simulated. |
| Query efficiency tests | 3 passed. |
| Final isolated regression suite | 196 passed, no failures. |
| Django system check / migrations | No issues / no model changes pending. |
| Fresh local schema / static collection | Passed; hashed logo returned HTTP 200. |
| Earlier isolated smoke | Before signup changes: register, login/logout, home, privacy, course persistence, weekly capacity and planner passed. |

### New test cases

The new tests check rollback of seven changed availability rows, course deletion rollback, plain-text validation, direct database progress and capacity constraints, unique weekday, masked email, hashed password, owner separation, privacy page, a database failure in language middleware and rejection of a POST without CSRF.

### Controlled failure test evidence

Actual output: SAFETY DEMO: seven tentative updates -> controlled DB failure -> all seven rolled back; HTTP 503 graceful page; safe ERROR log.

The same test verifies the returned page text and logs only the operation phase and exception class. An optional flag saves the actual HTML response for the local demonstration. It does not introduce a production fault toggle.

### Test boundaries

The test environment uses isolated SQLite and in-memory/mock email delivery. Production-style settings also use a disposable SQLite file for smoke checks. Live PostgreSQL row-lock behavior and actual Brevo delivery must be verified separately. Test results must not be described as a live Neon integration certification.


## 13.1 Performance verification

In an early version, a plan update repeatedly loaded exams, capacity and progress. A network trip for each query can delay a page even when the database processes each query quickly.

### Changes in a5abf6f

Django now loads related course and note records together. Each operation reuses the same capacity and progress data. A weekly update writes seven validated rows in a batch. The planner reuses identical forecasts within one calculation. Recovery checks compare deadline gaps before calculating the final score.

### Local comparison

The sample account had four courses with eight notes each. Each note took 60 estimated minutes. Exams were 4, 6, 8 and 16 days away. Daily capacity was two notes and 120 minutes. The table counts SQL statements with Django's test client and in-memory SQLite.

| Operation | Before | After |
|---|---|---|
| Dashboard | 98 | 54 |
| Planner page | 75 | 29 |
| Plan update and redirect | 179 | 76 |
| Risk list | 80 | 12 |
| Recovery example with a shortfall | 1,800 | 43 |
| Weekly routine update and redirect | 211 | 81 |
| What If preview | 116 | 49 |

### What the results show

Three regression tests check query counts, plan stability and risk calculations. A separate comparison found identical task outputs in 400 comparisons across 100 synthetic cases and four rule versions. These checks do not cover all possible schedules.

The recovery example took 7.19 seconds before and 2.69 seconds after in one local run. The dashboard used fewer queries but took slightly longer in that run. Real network latency and server startup time were not measured.


## 14. Risks, limitations and maintenance

| Risk | Mitigation / remaining action |
|---|---|
| Incorrect workload estimate | Progress and actual-time comparison; clearly label estimates; user can adjust planning. |
| Insufficient study time | Show unscheduled work and risk rather than claim full feasibility; optional scenario. |
| Database service or connection fails | Atomic multi-write operations, safe logs, standalone error message; retry after inspecting data. |
| Email service fails | Catch provider errors; generic feedback and diagnostics without tokens; confirm real delivery. |
| Cross-user exposure | Owner-scoped retrieval and form choices; test with separate accounts. |
| Concurrent writes | One active plan constraint and transaction locks; PostgreSQL-specific concurrency still needs verification. |
| Legacy invalid rows / migration | Back up; additive checks; inspect failed constraints before release. |
| Deployment and credentials | Separate environment values, DEBUG=False, HTTPS, review Git before sharing. |
| Provider capacity / retention | Monitor free-tier limits, domain expiry and provider backup/log policies. |

### Maintenance practice

Keep requirements within the supported dependency versions, run the full isolated suite after changes, review database migrations and collect static files before each deployment. Preserve actual commits and document changes. Avoid regressions in rule versions so that historical comparisons retain meaning.

### Known limitations

Default Django User email duplicate checks run at signup and verification; the database does not impose unique email across concurrent registrations. Student workload and available time are approximations. Do not describe planned or optional live checks as executed.


## 15. Evaluation trace and submission

| Rubric item | Evidence / demonstration |
|---|---|
| Architecture, quality (35) | README architecture, domain ERD, modular views/forms/services/engine, actual Git history and this revised report. |
| Functional demo, database (30) | Core flow and persistence, validation and DB constraints, 196 isolated tests and earlier smoke; demonstrate live PostgreSQL records. |
| Security, safety, ethics (20) | Typed forms, plain-text input, ORM, env secrets, atomic rollback/503/log test, masked email, password hashes, owner checks, privacy page. |
| Presentation, mastery (15) | Student's own 20-minute recording, explanation of code and real commits, live Q&A. |

### Presentation timing

| Time | Focus |
|---|---|
| 00:00–10:00 | Problem, architecture and relationships, actual individual contributions/Git decisions. |
| 10:00–16:00 | Live login, course/notes/exam, capacity, progress, risk/scenario, persistent data. |
| 16:00–20:00 | Security validation/secrets; controlled local failure test; privacy and ethical limitations. |

### Final checklist

Review this report and the live verification status. Commit tested source updates without including private .env, databases or virtual environments. Verify the deployment with personal demo data. Record the required screen and webcam video in 20 minutes or less and submit its accessible link, the repository URL and the 15–20 page PDF on time.

Live observations by the student include a What If comparison and a note that still showed 20% progress after a page refresh. The retained progress is UI evidence. A Neon query confirmed the same 20% value.