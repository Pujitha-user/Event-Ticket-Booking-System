# Event Ticket Booking System

A full-stack event ticket booking application built for a TDD kata. Users can register, browse and search upcoming events, book tickets and cancel bookings. Admins can create, update and delete events and add seats.

The backend was built **test-first** (Red → Green), and the commit history shows the failing-test commit followed by the implementation commit for each feature.

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10, FastAPI, Pydantic v2 |
| Database | MySQL, SQLAlchemy 2.0 (PyMySQL), Alembic migrations |
| Auth | JWT (PyJWT), bcrypt password hashing |
| Backend tests | Pytest, pytest-cov, HTTPX |
| Frontend | React, Vite, Tailwind CSS, React Router |
| Frontend tests | Vitest, React Testing Library |
| Version control | Git + GitHub (AI co-author attribution on commits) |

## Architecture

The backend uses a layered design. Business rules live only in the service layer, and routers stay thin.

```
routers (app/api)  ->  services (app/services)  ->  repositories (app/repositories)  ->  models (app/models)
   HTTP + status codes     business rules              database access                    SQLAlchemy tables
```

```
.
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routers (auth, events, bookings, health)
│   │   ├── core/           # config, security (JWT, bcrypt), dependencies, exceptions, clock
│   │   ├── models/         # SQLAlchemy models + UTCDateTime column type
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # business logic
│   │   ├── repositories/   # database queries
│   │   └── scripts/        # create_admin CLI
│   ├── alembic/            # database migrations
│   └── tests/
│       ├── unit/
│       └── integration/
├── frontend/               # React + Vite + Tailwind SPA
├── docs/                   # screenshots and test reports
└── prompts/                # exported AI chat history
```

Key design decisions:

- **Row locking for bookings.** Booking and cancelling lock the event row (`SELECT ... FOR UPDATE`), so two simultaneous requests cannot oversell the last seat.
- **UTC everywhere.** MySQL `DATETIME` does not store time zones, so a custom `UTCDateTime` column type stores UTC and always returns timezone-aware datetimes. API timestamps carry an explicit UTC offset.
- **Price snapshot.** A booking stores `total_price` at booking time, so later price changes never alter past bookings.
- **Admins cannot self-register.** Registration always creates a normal user. Admins are created with a CLI script.
- **Self-contained migrations.** Migrations do not import application code, so they keep working if the application code changes.

## Setup (Backend)

Prerequisites: Python 3.10+, MySQL 8, Git. Commands are for Windows PowerShell.

1. Create the two MySQL databases (one for the app, one for tests):

   ```sql
   CREATE DATABASE event_ticket_booking CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE DATABASE event_ticket_booking_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

2. Create a virtual environment and install dependencies:

   ```powershell
   cd backend
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

   If PowerShell blocks the activate script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

3. Create your environment file and fill in your values:

   ```powershell
   copy .env.example .env
   ```

   | Variable | Purpose |
   |---|---|
   | `DATABASE_URL` | `mysql+pymysql://USER:PASSWORD@localhost:3306/event_ticket_booking` |
   | `TEST_DATABASE_URL` | same, with the `event_ticket_booking_test` database |
   | `JWT_SECRET_KEY` | a long random secret |
   | `JWT_ALGORITHM` | `HS256` |
   | `ACCESS_TOKEN_EXPIRE_MINUTES` | e.g. `60` |

   `.env` is git-ignored. Never commit it.

4. Apply the database migrations:

   ```powershell
   alembic upgrade head
   ```

5. Start the API:

   ```powershell
   uvicorn app.main:app --reload
   ```

## Setup (Frontend)

Prerequisites: Node.js (LTS).

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

## Running Tests

Backend (from `backend/`, with the virtual environment active). The tests use the separate `event_ticket_booking_test` MySQL database:

```powershell
python -m pytest
```

This also prints the coverage table (configured in `pytest.ini`).

Frontend (from `frontend/`):

```powershell
npm test
```

## API Documentation

All routes are prefixed with `/api`. Errors are returned as JSON with a clear `detail` message. Interactive documentation is available at `/docs` while the backend runs.

| Method | Endpoint | Access | Description | Main status codes |
|---|---|---|---|---|
| GET | `/api/health` | Public | Service health | 200 |
| GET | `/api/health/db` | Public | Database connectivity | 200 |
| POST | `/api/auth/register` | Public | Register a user (role is always `user`) | 201, 409, 422 |
| POST | `/api/auth/login` | Public | Log in, returns a JWT | 200, 401, 422 |
| GET | `/api/auth/me` | Logged in | Current user | 200, 401 |
| GET | `/api/events` | Logged in | Upcoming events, soonest first | 200, 401 |
| GET | `/api/events/search` | Logged in | Search by name, venue, category, date range, price range | 200, 401, 422 |
| GET | `/api/events/{id}` | Logged in | One event | 200, 404 |
| POST | `/api/events` | Admin | Create an event | 201, 401, 403, 409, 422 |
| PUT | `/api/events/{id}` | Admin | Partial update (does not change seats) | 200, 403, 404, 409, 422 |
| DELETE | `/api/events/{id}` | Admin | Delete an event (refused if it has bookings) | 204, 403, 404, 409 |
| POST | `/api/events/{id}/book` | Logged in | Book tickets, body `{"tickets": 2}` | 201, 404, 409, 422 |
| POST | `/api/events/{id}/add-seats` | Admin | Add seats, body `{"seats": 50}` | 200, 403, 404, 422 |
| GET | `/api/bookings/me` | Logged in | The user's bookings, newest first | 200, 401 |
| POST | `/api/bookings/{id}/cancel` | Booking owner | Cancel a booking | 200, 403, 404, 409 |

Search filters (all optional, combined with AND): `name`, `venue` (partial, case-insensitive), `category`, `date_from`, `date_to` (YYYY-MM-DD, inclusive), `min_price`, `max_price` (inclusive).

## Business Rules

| Rule | Where it is enforced |
|---|---|
| Event codes are unique (trimmed, case-insensitive). Create or update with an existing code returns 409. | Event service + unique database index |
| Ticket count must be a whole number of at least 1 and not exceed the seats available. Invalid requests are rejected and seats do not change. | Booking schema (422) + booking service (409) |
| An event whose date and time have passed cannot be booked. | Booking service |
| Every booking stores user, event, tickets, total price (price at booking time × tickets), booking time and status (`confirmed` / `cancelled`). | Booking model + booking service |
| Only the user who made a booking can cancel it, and only before the event starts. Cancelling returns the tickets to the seats available. A booking cannot be cancelled twice. | Booking service |
| Only admins can create, update and delete events and add seats. | `require_admin` dependency |
| Seats change only through bookings, cancellations and the add-seats endpoint (not through PUT). | Event schema + services |
| An event with bookings cannot be deleted. | Event service |

## Demo Link / Video Link

https://drive.google.com/file/d/1JLcbtIvL-k5fIJoqirYNxG49ADYjGi67/view?usp=sharing

## Test Report

| Suite | Tests | Result | Coverage |
|---|---|---|---|
| Backend (Pytest + HTTPX) | 120 | all passed | 96% |
| Frontend (Vitest + React Testing Library) | 15 | all passed | not measured |


The backend is covered by unit tests (security, models, admin seeding, dependencies) and integration tests (auth, events, search, bookings) that run against a real MySQL test database.

## Deployment

Not deployed. The project runs locally as described above.

## Known Limitations

- Not deployed, and there is no CI pipeline yet.
- The login token is stored in `localStorage`. An httpOnly cookie would be safer.
- No rate limiting on login.
- The "last seat" concurrency test runs requests one after another. A test with truly parallel requests would prove the row lock under load.
- The admin page lists upcoming events only, because `GET /api/events` returns upcoming events.
- Frontend test coverage is limited to key logic and components.

## My AI Usage

**Tools used:** GitHub Copilot (Agent mode in VS Code) and Claude (Anthropic).

**How I used them:**
- **Claude** helped me plan the project phases (setup, auth, events, search, bookings, frontend) and write the detailed prompts I gave to Copilot, including the business rules and edge cases for each step.
- **GitHub Copilot** wrote the tests and the code. For each backend feature I had Copilot write the failing tests first and committed them (Red), then had it write the minimum implementation (Green), and committed again. Every AI-assisted commit has a `Co-authored-by` trailer.
- I reviewed the output of every step, ran the test suite myself, and made all the commits.

**What I caught and fixed along the way:**
- MySQL `DATETIME` drops time zones, which would have made the "event already started" check unreliable. I added a failing test for it and a custom UTC column type.
- The first generated Alembic migration imported application code. I made it self-contained.
- The newest `pytest` crashed on my Python 3.10.0, so I pinned `pytest` to 8.4.2.
- Running the admin script by hand revealed a crash after saving the user (a detached database object), which my tests had not covered.

**Reflection:** AI made the repetitive work, such as test scaffolding, schemas and boilerplate, much faster, and the Red → Green rhythm kept it honest because failing tests defined what "done" meant. Its output still needed review. It sometimes made assumptions I had to correct, and it only tested what I asked it to test, so gaps like the admin script crash only showed up when I ran the app myself. The quality of the result depended on how precisely I specified the rules in the prompts. Next time I would write more frontend tests earlier and set up CI from the start.

