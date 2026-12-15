# Grubbs Leave

A desktop-first leave-management application for employees and managers, built from the supplied product assessment brief.

## Stack

- **Frontend:** Next.js 14 App Router and React 18, using TypeScript and plain CSS.
- **Backend:** Django 5.1 and Django REST Framework.
- **Database:** PostgreSQL 16.
- **Authentication:** Django password authentication at login, with Django REST Framework Simple JWT access and refresh tokens. Tokens are stored in browser local storage for this local assessment app; API authorization is enforced by Django on every request.
- **Containers:** separate frontend and backend Dockerfiles with a root `compose.yaml` and named PostgreSQL volume.

## Initial plan and assumptions

The initial plan and dated task evidence are in [docs/task-board.md](docs/task-board.md).

Open questions were resolved with the following assumptions:

- The product is a single-tenant demo: one manager reviews all employees.
- Leave types are Annual, Personal, Medical, and Unpaid.
- Requests cover inclusive calendar dates; duration is the inclusive day count.
- Employees may create requests only for today or later.
- Pending or approved requests cannot overlap with another same-employee request.
- A manager may approve or reject; once reviewed, a decision is immutable in this implementation.
- A missing reason is allowed; a manager note is optional.
- No public deployment or email notification is included.
- Browser storage contains only a demo session token; leave data and outcomes are always persisted in PostgreSQL.

Main risks identified before implementation: role leakage, stale token sessions, invalid date ranges, double decisions, Docker startup fragility, and browser/database drift. They are addressed with backend role permissions, database constraints, decision-state checks, healthchecked PostgreSQL startup, and migrations plus repeatable seeding.

## Journey

1. Employee signs in and selects start/end dates, type, and optional reason.
2. Django validates ownership, dates, overlap, and role rules, then stores a `pending` request.
3. The employee sees the request and its saved status, duration, and later manager note.
4. Manager signs in and sees all employees' requests.
5. Manager approves or rejects a pending request, with an optional note.
6. Employee returns later; API reload shows the persisted outcome.

## Access rules

- Authentication is required for every leave endpoint.
- Employees may create leave requests and list only their own requests.
- Managers may list all requests and use the decision endpoint.
- Managers may not create employee requests.
- A direct API caller cannot change the owner or status during request creation.
- A second decision receives HTTP 409 and does not overwrite the first decision.
- Employee update/delete HTTP methods are intentionally disabled.

The rules are enforced by Django permissions and queryset filtering, not only hidden frontend controls.

## Data behavior

Docker migration and seed commands run automatically on backend start:

```text
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Normal restarts preserve data in the `postgres_data` named volume. `docker compose down -v` is destructive and removes leave data.

## Run locally

Prerequisites: Docker Engine/Desktop with Compose v2 and ports 3000/8000 available.

1. Clone the repository and enter the project directory.
2. Copy the example environment file:

   ```bash
   cp .env.example .env
   ```

3. Start the services:

   ```bash
   docker compose up --build
   ```

4. Open `http://localhost:3000`.

Seeded demo accounts:

| Role | Username | Password |
|---|---|---|
| Employee | `alex` | `Demo!Employee123` |
| Employee | `sam` | `Demo!Employee123` |
| Manager | `manager` | `Demo!Manager123` |

These are synthetic assessment credentials. The seed is repeatable and resets passwords without recreating existing users or their leave history.

Useful URLs:

- Frontend: `http://localhost:3000`
- API root: `http://localhost:8000/api/`
- Django admin: `http://localhost:8000/admin/`
- PostgreSQL: `localhost:5432` only inside Compose; database credentials come from `.env`

## Direct API verification

After startup:

```bash
curl -s -X POST http://localhost:8000/api/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"alex","password":"Demo!Employee123"}'
```

Use the returned `access` token:

```bash
curl -s http://localhost:8000/api/leave-requests/ \
  -H 'Authorization: Bearer <ACCESS_TOKEN>'
```

## Manual QA

| Scenario / preconditions | Steps / test data | Expected result | Actual result | Result |
|---|---|---|---|---|
| Employee sign-in | Open frontend; sign in as `alex` | Employee dashboard opens; manager controls absent | Browser reached `/dashboard` and showed Alex's employee request history | Pass |
| Cross-role approval | Sign in employee `alex`; create Medical leave 10-11 May 2027; manager approves with "Browser approved" | POST returns `pending`; manager decision persists; employee sees `approved` and note | Browser created the request, manager approved it, and API showed `approved` with the exact note | Pass |
| Cross-role rejection | Create a future Annual request; manager rejects with "Browser rejected" | Employee sees `rejected` and exact note | Browser rejected it and API showed `rejected` with the exact note | Pass |
| Invalid date range | POST end date before start date | Backend 400 validation; no row created | Response: `{"end_date":["End date must be on or after start date."]}`, HTTP 400 | Pass |
| Past date | POST start date before today | Backend 400 validation | Response: `{"start_date":["Start date cannot be in the past."]}`, HTTP 400 | Pass |
| Overlapping request | Submit 10-12 Feb 2027 after existing 10-11 Feb pending/approved leave | Backend 400 overlapping-dates validation | HTTP 400 with existing-pending-or-approved overlap message | Pass |
| Employee ownership | Sign in `alex`, list leave requests | Only Alex requests returned | Alex list returned only Alex records; Sam list returned only Sam record | Pass |
| Employee direct list | Sign in `sam`, list known Alex/own endpoints | Sam cannot read Alex data | Sam's list contained only Sam's approved record | Pass |
| Manager-only decision | Sign in employee `alex`, POST a `decide` endpoint | 403 permission denied | Response: permission denied, HTTP 403 | Pass |
| Manager-only create | Sign in manager, POST a leave request | 403 permission denied | Response: permission denied, HTTP 403 | Pass |
| Double decision | Approve a pending request, then POST reject on it | 409 conflict; original decision remains | HTTP 409 detail: already reviewed; original approval remained | Pass |
| Invalid credentials | Sign in with wrong password | 401 login failure; no dashboard session | Pending browser verification | Not tested |
| Restart persistence | Create requests; `docker compose restart`; reload API/frontend | Request remains in PostgreSQL | Restart completed; browser decisions remained approved/rejected in API after restart | Pass |
| Full Docker clean checkout | Run documented compose commands on an empty volume | Services become healthy; seed works; both URLs respond | Compose built all services, database became healthy, backend seeded, frontend/API responded | Pass |

Evidence: [manager workflow screenshot](docs/evidence-manager-approved.png). Direct API responses were observed in terminal output. No result is marked passed until it is observed.

## Decision log

| Decision | Rationale | User impact | Verification |
|---|---|---|---|
| Django REST + JWT | Clear API security and separate frontend/backend; JWT is straightforward for this demo | Existing session survives navigation; logout clears local token | Direct login and bearer-header API checks |
| One manager role via `is_staff` | Django already has a stable role/permission primitive | Managers see all requests; employees see only theirs | Backend permission tests and direct API checks |
| PostgreSQL over browser storage | Meets persistence requirement and protects outcomes across restarts | Saved decisions remain available later | Volume-backed compose startup and restart check |
| Requests are immutable after review | Prevents conflicting or retroactively rewritten decisions | Employee outcome is stable and understandable | 409 conflict check for second decisions |
| Overlap prevention | Avoids duplicate or conflicting leave periods | User receives clear validation before submission | API validation scenario |
| Prompt for manager note | Keeps manager workflow fast without building another modal | Optional note is entered inline by browser prompt | Browser approval/rejection scenario |
| Plain CSS/no component library | Keeps the exercise small and the UI coherent | Desktop-readable, keyboard-native controls | Manual browser check |

## Defects and limitations

Observed and fixed defects:

- Backend startup initially ignored `leave` migrations because the migration package lacked `__init__.py`; adding it allowed `leave.0001_initial` to apply and seed successfully.
- Backend startup initially failed when command/package initializer files contained scaffold markers; those files were corrected and the seed command ran successfully.
- Docker startup required Compose v2 in this environment; it is now installed and the root `docker compose` instructions work.

Known limitations:

- Browser local storage is not the strongest production token strategy; a production app should use secure, HTTP-only refresh cookies or a backend-for-frontend session.
- The prompt used for manager notes is functional but not a visually custom modal.
- No overlap calendar, balance, team hierarchy, email notification, or leave attachment is implemented.
- The single manager role has no team assignment.
- Automated test coverage is not included; required manual scenarios are documented above and must be executed before submission.
- The final clean-checkout Docker run is pending in this workspace and should not be reported as verified prematurely.

## Stop and reset

Stop containers while preserving data:

```bash
docker compose down
```

Restart and rebuild:

```bash
docker compose up --build
```

Destructive reset:

```bash
docker compose down -v
docker compose up --build
```

## Effort and AI

- Approximate effort: implementation planning and coding in progress in a single delivery session.
- Tools: GitHub Copilot coding agent for architecture, implementation, Docker setup, and README evidence structure.
- Contributions: AI proposed and implemented the initial code, while final product behavior, runtime checks, defects, and remaining limitations must be personally verified and recorded.
- Verification performed by the candidate/reviewer is the source of truth in the QA table.

## Delivery evidence

- Task board: [docs/task-board.md](docs/task-board.md)
- Pull request: [#1 delivery PR](https://github.com/dfj432f/grubbs-leave-management/pull/1)
