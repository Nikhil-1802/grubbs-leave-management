# Grubbs Leave Management

A role-based leave-management application for employees and HR. It includes leave requests, HR decisions, annual leave balances, public holidays, password help, upcoming events, and user management.

---

## Features

### Employees

- Sign in with a demo or assigned account.
- Submit annual, personal, sick, or unpaid leave requests.
- Select an inclusive start and end date.
- View request status, duration, and HR notes.
- Track annual, sick, and personal leave balances.
- Request password help when locked out.
- Change passwords and upload a profile picture.

### HR

- Review and decide on all employee leave requests.
- Approve or reject pending requests with an optional note.
- Manage employee accounts and leave policies.
- Resolve password-help requests and issue temporary passwords.
- Manage public holidays, system settings, and upcoming events.

---

## Technology stack

| Area | Technology |
|---|---|
| Frontend | Next.js 16 App Router, React 19, TypeScript |
| Styling | Plain CSS |
| Backend | Django 5.1, Django REST Framework |
| Authentication | Django authentication, Simple JWT |
| Database | PostgreSQL 16 |
| Containers | Docker Compose |

---

## Project structure

```text
grubbs-leave-management/
├── backend/
│   ├── config/                    # Django project settings and URLs
│   └── leave/                     # Models, API views, serializers, migrations
├── frontend/
│   └── app/                       # Next.js pages, API client, and styles
├── docs/
│   ├── task-board.md              # Implementation plan and progress
│   └── evidence-manager-approved.png
├── compose.yaml                   # Frontend, backend, and PostgreSQL services
└── .env.example                   # Example local environment variables
```

---

## Run with Docker

### Prerequisites

- Docker Desktop or Docker Engine
- Docker Compose v2
- Ports `3000`, `8000`, and `5432` available

### Start the application

1. Copy the example environment file:

   ```bash
   cp .env.example .env
   ```

2. Build and start the services:

   ```bash
   docker compose up --build
   ```

3. Open the application:

   - Frontend: [http://localhost:3000](http://localhost:3000)
   - Backend API: [http://localhost:8000/api/](http://localhost:8000/api/)

On backend startup, Django applies migrations and runs the repeatable demo seed command.

### Stop the application

Keep PostgreSQL data:

```bash
docker compose down
```

Restart and rebuild:

```bash
docker compose up --build
```

Remove containers and delete all persisted data:

```bash
docker compose down -v
docker compose up --build
```

> `docker compose down -v` deletes the named `postgres_data` volume and cannot be undone.

---

## Demo accounts

| Role | Username | Password |
|---|---|---|
| Employee | `alex` | `Demo!Employee123` |
| Employee | `sam` | `Demo!Employee123` |
| HR | `hr` | `Demo!Hr123` |

The demo credentials are synthetic. The seed command resets demo passwords when it runs, while preserving existing leave history.

---

## Leave workflow

1. An employee signs in and submits a leave request.
2. Django validates the owner, date range, leave type, overlap, and role.
3. The request is stored with `pending` status.
4. HR reviews the employee's request and approves or rejects it.
5. The first HR decision becomes final.
6. The employee sees the persisted status and HR note after refreshing or signing in again.

### Leave rules

- Requests include both the start and end dates.
- Employees can select today or a future date.
- End date cannot be before start date.
- Pending or approved requests cannot overlap for the same employee.
- Employees can only view their own requests.
- HR can view all requests and make decisions.
- HR cannot create employee leave requests.
- Requests cannot be changed through employee update or delete endpoints.
- A second decision returns `409 Conflict` and does not replace the first decision.

---

## Data and persistence

PostgreSQL stores:

- User accounts and roles
- Leave requests and HR notes
- Leave-policy balances
- Public holidays
- HR announcements and upcoming events
- Password-help requests
- Profile-picture metadata

The JWT access token is stored in browser local storage for this local demo. Leave data and decisions are not derived from browser state; they remain in PostgreSQL and are protected by Django REST permissions.

Approved leave requests reduce the applicable annual, sick, or personal balance. Pending requests do not reduce balances.

---

## API overview

Base URL:

```text
http://localhost:8000/api/
```

| Method | Endpoint | Access |
|---|---|---|
| `POST` | `/auth/login/` | Public |
| `POST` | `/auth/refresh/` | Authenticated session |
| `POST` | `/auth/forgot-password/` | Public |
| `POST` | `/auth/change-password/` | Authenticated |
| `GET`, `PUT` | `/auth/profile-picture/` | Authenticated |
| `GET`, `POST` | `/leave-requests/` | Employee or HR |
| `POST` | `/leave-requests/{id}/decide/` | HR |
| `GET` | `/leave-entitlements/` | Authenticated |
| `GET`, `POST`, `PATCH`, `DELETE` | `/users/` | HR |
| `GET`, `POST`, `PATCH` | `/leave-policy/` | HR |
| `GET`, `POST`, `PATCH`, `DELETE` | `/public-holidays/` | Authenticated to read; HR to change |

### Login example

```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"alex","password":"Demo!Employee123"}'
```

Use the returned access token:

```bash
curl http://localhost:8000/api/leave-requests/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Forgot-password requests are reviewed by HR at `/api/password-reset-requests/`. HR can resolve a request and set a temporary password for the employee.

---

## Configuration

The `.env.example` file contains the local defaults:

```dotenv
POSTGRES_DB=leave_db
POSTGRES_USER=leave_user
POSTGRES_PASSWORD=leave_password
DJANGO_SECRET_KEY=change-this-secret-in-production
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,backend
CORS_ALLOWED_ORIGINS=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

Change secrets and database credentials before using the application outside local demonstration.

---

## Use the hosted application

- Website: [https://grubbs-leave-web.onrender.com](https://grubbs-leave-web.onrender.com)
- API: [https://grubbs-leave-api.onrender.com/api/](https://grubbs-leave-api.onrender.com/api/)

The API root lists the available routes publicly. User data and other API resources still require a valid sign-in token.

Open the website, choose the Employee or HR sign-in option, and enter the username and password provided by your HR administrator. The hosted employee account is `alex`; the HR account is `hr1`. Hosted passwords are deliberately not published in this repository. Change the initial password after your first sign-in.

HR can create additional accounts from the user-management area of the HR portal. Accounts created there, along with leave requests and related records, are saved in the hosted PostgreSQL database; they are not stored only in the browser.

### Where hosted data is stored

The database is the Render PostgreSQL service named `grubbs-leave-db`. In the Render dashboard, open that database service to inspect its status and use its connection details. The API connects using Render's internal database URL. If external database traffic is disabled, connect through the API or enable only a narrowly scoped IP allowlist for administrative access; do not expose the database to broad IP ranges.

PostgreSQL persists user accounts, roles, leave requests, HR notes, leave balances, public holidays, announcements, and password-help requests. Uploaded profile pictures are on an ephemeral filesystem and may disappear after a restart or deploy. The free PostgreSQL database is scheduled to expire on January 16, 2027; back up the data and upgrade or migrate the database before then if the application must remain available.

## Deploy a public preview on Render

The root `render.yaml` defines the frontend, Django API, and PostgreSQL database. To create another deployment:

1. Push this repository and the `render.yaml` file to GitHub.
2. In Render, create a **Blueprint** and connect the repository and branch containing the file.
3. Enter a unique `INITIAL_HR_USERNAME` and a strong `INITIAL_HR_PASSWORD` when prompted. These create the first HR account once; they do not overwrite an existing account.
4. Wait for the frontend and API deploys to finish. Render shows the frontend's public `onrender.com` URL in its dashboard.

The deployment does not run `seed_demo`, so the published app does not contain the local demo accounts above. Free web services can sleep when idle. Do not use a free preview for real employee information; use paid persistent hosting and storage for production.

For local Docker use, Compose continues to seed the demo accounts as described above.

---

## Verification

The application has been manually checked across employee and HR workflows, direct API calls, Docker startup, and PostgreSQL restart behavior.

| Scenario | Result |
|---|---|
| Employee sign-in | Pass |
| HR approval and employee visibility | Pass |
| HR rejection and employee visibility | Pass |
| Invalid date range | Pass |
| Past start date | Pass |
| Overlapping leave request | Pass |
| Employee ownership and list filtering | Pass |
| HR-only decision permission | Pass |
| HR-only create permission | Pass |
| Double decision returns conflict | Pass |
| Docker restart preserves data | Pass |
| Existing-volume Docker startup | Pass |

The full dated task board and remaining project ideas are recorded in [docs/task-board.md](docs/task-board.md).

---

## Known limitations

- Browser local storage is not the strongest production token strategy. A production deployment should use secure session storage or HTTP-only refresh cookies.
- Changing a password does not revoke previously issued JWT access tokens before they expire.
- HR password help requires identity confirmation through a separate secure channel.
- The public-holiday calendar is seeded demo data and should be confirmed against an official 2026 Mauritius notice.
- Leave durations count inclusive calendar days. Weekends and public holidays are not excluded.
- The implementation is single-tenant; team hierarchies and leave-approval chains are not included.
- No email delivery or leave attachments are included.
- The HR note prompt is a browser prompt rather than a custom modal.

---

## Development

Frontend scripts:

```bash
cd frontend
npm install
npm run dev
npm run build
npm start
```

Backend tests:

```bash
cd backend
python manage.py test leave
```
