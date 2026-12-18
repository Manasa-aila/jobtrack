# JobTrack

A job-application tracker: a drag-and-drop Kanban board, a searchable table, a stats dashboard,
email reminders, and a resume-vs-job-description keyword matcher.

[![CI](https://github.com/Manasa-aila/jobtrack/actions/workflows/ci.yml/badge.svg)](https://github.com/Manasa-aila/jobtrack/actions/workflows/ci.yml)
![Coverage](https://img.shields.io/badge/backend%20coverage-97%25-brightgreen)
![Python](https://img.shields.io/badge/python-3.12-blue)
![TypeScript](https://img.shields.io/badge/typescript-strict-blue)

![JD match page: a score, weighted matched and missing skills, and role words](docs/jd-match.png)

## Features

- **Board:** five columns (wishlist, applied, interview, offer, rejected). Drag cards between and within
  columns with mouse or keyboard. The move is optimistic and rolls back with a toast if the server rejects it.
- **Table:** search, status filter, sort and paging over the same data.
- **Dashboard:** applications per week, the funnel (how many applications ever reached each stage),
  response rate and average days per stage, all computed from status history. Each chart has a "View table" toggle.
- **Reminders:** "Remind me" on any application. A Celery beat job finds due reminders and a worker emails them.
- **JD match:** paste a job description, pick a resume, and get a weighted keyword-coverage score
  with the matched and missing skills sorted by importance.
- **Auth:** register / login with a short-lived JWT in memory and a rotating httpOnly refresh cookie.

## Stack

| Layer | Tech |
| --- | --- |
| API | FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic, PyJWT, bcrypt, slowapi |
| Data | PostgreSQL 16 (UUID keys) |
| Jobs | Celery + Redis (worker and beat), MailHog for local email |
| Web | React 18, TypeScript (strict), Vite, TanStack Query, dnd-kit, Recharts |
| Quality | pytest (97% coverage, gate at 70%), Vitest, Ruff, Black, GitHub Actions, Dependabot |

## Quick start

Requirements: Docker, Python 3.11+, Node 20+.

```bash
# 1. Backing services: Postgres (host port 5433), Redis, MailHog
docker compose up -d db redis mailhog

# 2. API  (http://localhost:8000, docs at /docs)
cd backend
python -m venv .venv
.venv/Scripts/activate          # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # Windows: copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload

# 3. Web  (http://localhost:5173, proxies /api to :8000)
cd ../frontend
npm ci
npm run dev
```

Open http://localhost:5173/register, create an account, and you are in.

**Reminders** need a worker and beat running, and email lands in MailHog at http://localhost:8025:

```bash
cd backend
celery -A app.worker.celery_app worker --loglevel=info -P solo   # -P solo is required on Windows
celery -A app.worker.celery_app beat --loglevel=info
```

Beat checks every 15 minutes, and its first check happens one full interval after it starts.

`docker compose up` also runs the API, worker and beat as containers if you prefer.
A `Makefile` wraps these commands (`make up`, `make api`, `make web`, `make check`, ...).

> Postgres is published on **5433**, not 5432, so it does not collide with a local PostgreSQL install.

## Tests and checks

```bash
cd backend  && pytest --cov && ruff check . && black --check .
cd frontend && npm run typecheck && npm test && npm run build
```

CI (`.github/workflows/ci.yml`) runs the same, plus a migration round trip
(`upgrade head` → `downgrade base` → `upgrade head`) against a real Postgres, and an advisory
`pip-audit` / `npm audit` job.

## API overview

All routes are under `/api/v1`. Everything except register, login, refresh and logout needs a bearer token.

| Area | Endpoints |
| --- | --- |
| Auth | `POST /auth/register`, `/auth/login` (5/min/IP), `/auth/refresh`, `/auth/logout`; `GET /me` |
| Applications | `GET /applications` (`status`, `q`, `sort`, `page`, `size`), `POST`, `GET /{id}`, `PATCH /{id}`, `PATCH /{id}/move`, `DELETE /{id}` |
| Stats | `GET /stats/summary`, `/stats/funnel`, `/stats/weekly?weeks=` |
| Reminders | `POST /applications/{id}/reminders`, `DELETE /reminders/{id}` |
| Resumes | `GET /resumes`, `POST /resumes`, `DELETE /resumes/{id}` |
| JD match | `POST /jd-match` with `{resume_id, job_description}` |

## Design decisions

- **Layering:** router → service → model. Routers handle HTTP, services hold the rules, so the rules are unit-testable without HTTP.
- **Tenancy:** every service takes the caller's `user_id` and filters by it. Someone else's row returns 404, not 403,
  so ids cannot be probed. A cross-user test exists for every resource.
- **Kanban ordering:** `position` is a float. A drop sends the midpoint between its neighbours, so one row changes.
  The column is renumbered only if a gap falls below 1e-6.
- **Stats from history:** `status_history` is written on create and on every status change. The funnel counts
  applications that *ever* reached a stage, so moving a card backwards never makes the funnel shrink.
- **Reminders off the request path:** beat enqueues one task per due reminder. The task locks the row
  (`FOR UPDATE SKIP LOCKED`), marks it `sent` only after SMTP succeeds, and retries with backoff, so a crash
  can delay an email but not duplicate or lose it.
- **Tokens:** the access token lives in memory only (nothing in localStorage). The refresh token is an httpOnly
  cookie scoped to `/api/v1/auth`, rotated on use. Access and refresh tokens are not interchangeable.
- **JD match:** deliberately simple and explainable, with no ML or external API. Text becomes canonical terms
  (multi-word skills by longest-phrase match against a skills dictionary, synonyms such as `k8s` → `kubernetes`,
  plural folding, stop words dropped). A term's weight is its count in the job description, tripled for known
  skills. The score is the share of weight your resume covers. Role words (engineer, backend) are shown but not scored.

## Known limitations

- The rate limiter is in-memory, so it is per process. Use a Redis-backed store if you run several API instances.
- The JD skills dictionary is hand-written (`backend/app/services/jd_match.py`). A skill that is not in it
  still counts as a plain word, with no synonyms.
- Resumes cannot be edited, only deleted and re-added.
- Reminders can be created from the UI but not yet listed or cancelled there. The API supports it.
- Email is SMTP only. There is no deployment configuration yet.

## Project layout

```
backend/    FastAPI app (app/api, app/services, app/models, app/schemas, app/worker), Alembic, tests
frontend/   React app (src/api, src/hooks, src/features, src/routes)
docs/       Screenshots
.github/    CI workflow and Dependabot config
docker-compose.yml, Makefile
```
