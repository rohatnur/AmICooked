# Architecture and data model

The presentation layer is composed of Django templates, HTML, CSS and JavaScript. Views process requests and validate Django forms. Services coordinate application use cases and the pure scheduler/risk engine. Django ORM persists state in PostgreSQL on Neon (SQLite in isolated tests). The app uses server-rendered request/response routes, not REST endpoints.

## Domain ER diagram

```mermaid
erDiagram
    USER ||--o| PROFILE : has
    USER ||--o{ COURSE : owns
    COURSE ||--o{ LECTURE_NOTE : contains
    COURSE ||--o{ EXAM : schedules
    EXAM ||--o{ EXAM_NOTES : selects
    LECTURE_NOTE ||--o{ EXAM_NOTES : selected
    USER ||--o{ WEEKLY_AVAILABILITY : sets
    USER ||--o{ DATE_OVERRIDE : sets
    USER ||--o{ STUDY_PLAN : has
    COURSE o|--o{ STUDY_PLAN : priority
    STUDY_PLAN ||--o{ PLAN_TASK : contains
    LECTURE_NOTE o|--o{ PLAN_TASK : refers
    USER ||--o{ DAILY_GOAL : tracks
    USER ||--o{ STUDY_SESSION : records
    LECTURE_NOTE o|--o{ STUDY_SESSION : refers
    USER ||--o{ ANALYSIS : saves
    EXAM o|--o{ ANALYSIS : relates
    USER ||--o{ USER_ACHIEVEMENT : earns
    ACHIEVEMENT ||--o{ USER_ACHIEVEMENT : defines
```

PROFILE is optional until created; a user has at most one profile. EXAM_NOTES is Django's automatically generated many-to-many through table. Standard Django admin, permission, session and migration tables are omitted. Plan task, session and analysis references can become null after the referenced object is deleted; history labels are retained until user deletion. Owned records cascade when the whole account is deleted.

## Core routes and operations

| Route (representative) | Method | Contract |
|---|---|---|
| /accounts/register/ | GET/POST | Validate form and send a code. Store pending details with a password hash in the server session. |
| /accounts/register/verify/ | GET/POST | Same browser, eight digits, 10 minutes, five attempts. Resend after 60 seconds. Create User and Profile atomically after verification, then redirect to login. |
| /accounts/login/ | GET/POST | Authenticate and establish session |
| /courses/add/ | GET/POST | Validate plain label and save owned course |
| /courses/lectures/<id>/progress/ | POST | Owner check; bounded progress; write session/plan updates atomically |
| /exams/ | GET | List owned exam preparation state |
| /planner/availability/ | GET/POST | Validate capacity and save weekly rows with regenerated plan |
| /planner/task/<id>/complete/ | POST | Owner check; reject stale/completed task; update progress and task |
| /simulation/ | GET/POST | Preview or explicitly apply a signed scenario |
| /analysis/ | GET | Preparation-risk summaries |
| /progress/ | GET | History and time-estimate comparison |
| /accounts/delete-account/ | GET/POST | Password check; send email-confirmation link; separate final POST |
| /accounts/privacy/ | GET | Explain data use, deletion and recommendation limits |

## Sequence: user updates weekly capacity

```mermaid
sequenceDiagram
    participant B as Browser
    participant V as Django View + Form
    participant T as atomic_operation / ORM
    participant S as Planner Service
    participant D as Database
    B->>V: POST capacity + CSRF
    V->>T: Open transaction
    T->>V: Validate form and scoped user
    V->>D: Save seven weekly rows
    V->>S: Generate plan
    S->>D: Lock user; write new plan/tasks
    alt All steps succeed
        T->>D: Commit
        V-->>B: Redirect to plan
    else Database error
        T->>D: Roll back
        T-->>B: Safe HTTP 503/409 page
    end
```

The safe error handler logs the operation and exception class without including raw form data. A test injects a failure after the seven rows are updated, and verifies rollback, logging and the returned page. It runs only inside the isolated test process.
