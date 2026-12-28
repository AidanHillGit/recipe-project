# Recipe App

[![API](https://github.com/AidanHillGit/recipe-project/actions/workflows/api.yml/badge.svg)](https://github.com/AidanHillGit/recipe-project/actions/workflows/api.yml)

A mobile recipe app for saving recipes, planning weekly grocery lists, and sharing recipes with friends. Built with a **Python (FastAPI) backend**, a **PostgreSQL** database, and a **React Native (Expo)** iPhone app.

This repository is being built in phases. **Phase 1** is a private recipe book: users create an account, sign in, and manage their own recipes.

---

## Phase 1 goals

A user can sign up, log in, and keep a private recipe book on their phone. Nobody else can see or change their recipes.

| Area | Status |
| --- | --- |
| Account sign-up with Argon2 password hashing |  Done |
| Log-in with signed, expiring JWT access tokens |  Done |
| Protected endpoints (`/auth/me`) |  Done |
| Recipes: create, list, read, delete (owner-only) |  Done |
| Automated tests, linting and CI on every pull request |  Done |
| Recipes: ingredients, steps and editing |  Done |
| Recipes: tags and filtering by tag | Done |
| Recipes: photos | ✅ Done |
| Refresh tokens (stay logged in) |  Next |
| iPhone app: sign-up, log-in and recipe screens |  Planned |
| Hosted API and TestFlight build |  Planned |

Later phases add the grocery list (scaling recipes and merging ingredients), sharing and a public recipe feed, and suggestions that fill the gaps in a week's meal plan.

---

## Tech stack

| Part | Technology |
| --- | --- |
| API | Python, FastAPI, Pydantic, Pillow |
| Database | PostgreSQL 17, SQLAlchemy 2, Alembic migrations |
| Auth | Argon2 password hashing (pwdlib), JWT access tokens (PyJWT) |
| Mobile app | React Native, Expo, TypeScript *(in progress)* |
| Tooling | Docker Compose, pytest, Ruff, GitHub Actions |

---

## How it works

```
iPhone app  ──HTTPS + JSON──▶  FastAPI  ──SQL──▶  PostgreSQL
(Expo)                          │
                                ├─ checks the login token on every request
                                ├─ validates input with Pydantic schemas
                                └─ enforces owner-only access to recipes
```

The app never talks to the database directly. Every request goes through the API, which identifies the user from their token and only ever returns that user's own data.

---

## Project structure

```
recipe-project/
├── docker-compose.yml        PostgreSQL for local development
├── .github/workflows/        CI: lint, migrations and tests on every PR
├── api/                      Python backend
│   ├── app/
│   │   ├── main.py           FastAPI app and /health check
│   │   ├── config.py         Settings loaded from .env
│   │   ├── database.py       Database engine
│   │   ├── models.py         SQLAlchemy tables
│   │   ├── photos.py         Save and delete photos
│   │   ├── schemas.py        Request and response shapes
│   │   ├── security.py       Password hashing and tokens
│   │   ├── deps.py           Shared dependencies (database session, current user)
│   │   └── routers/
│   │       ├── auth.py       /auth endpoints
│   │       ├── recipes.py    /recipes endpoints, including photos
│   │       └── tags.py       /tags endpoint
│   ├── alembic/              Database migrations
│   └── tests/                pytest suite
└── mobile/                   React Native app (coming in Phase 1)
```

---

## Running it locally

**Requirements:** Python 3.14, Docker Desktop, Git.

**1. Start the database** (from the repo root):

```bash
docker compose up -d
```

**2. Set up the API** (from `api/`):

```bash
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements-dev.txt
```

**3. Configure settings.** Copy `.env.example` to `.env`, then replace `JWT_SECRET` with a random value:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

**4. Create the tables and start the API:**

```bash
alembic upgrade head
fastapi dev app/main.py
```

The interactive API docs are at **http://localhost:8000/docs**. Use **Authorize** there to log in and try the protected endpoints.

---

## API endpoints

| Method | Path | Description | Auth |
| --- | --- | --- | --- |
| GET | `/health` | API and database status | — |
| POST | `/auth/register` | Create an account | — |
| POST | `/auth/login` | Log in and receive an access token | — |
| GET | `/auth/me` | The logged-in user's profile | Required |
| POST | `/recipes` | Create a recipe | Required |
| GET | `/recipes` | List your recipes, newest first. Filter by tag with `?tag=dinner` | Required |
| GET | `/recipes/{id}` | Get one of your recipes | Required |
| DELETE | `/recipes/{id}` | Delete one of your recipes | Required |
| PATCH | `/recipes/{id}` | Edit one of your recipes | Required |
| GET | `/tags` | List your tags, in alphabetical order | Required |
| PUT | `/recipes/{id}/photo` | Upload or replace a recipe's photo (JPEG or PNG, up to 5 MB) | Required |
| GET | `/recipes/{id}/photo` | Get a recipe's photo | Required |
| DELETE | `/recipes/{id}/photo` | Remove a recipe's photo | Required |

Another user's recipe returns **404**, exactly like a recipe that doesn't exist, so the API never reveals that it's there.

---

## Tests and code quality

Tests run against a separate `recipes_test` database. Create it once:

```bash
docker compose exec db psql -U recipe -d recipes -c "CREATE DATABASE recipes_test"
```

Then, from `api/`:

```bash
pytest -v              # run the test suite
ruff check .           # lint
ruff format --check .   # check formatting
```

GitHub Actions runs all of these, plus the migrations from an empty database, on every pull request. `main` only accepts changes that pass.

---

## Design decisions

- **Owner-only by default.** Every recipe query is filtered by the logged-in user, and other users' recipes return 404 rather than 403.
- **Identity comes from the token, never the request body.** `owner_id` is set from the authenticated user, so a request can't create recipes on someone else's account.
- **Short-lived, signed tokens.** Access tokens expire after 30 minutes and carry only the user's id.
- **Migrations for every schema change.** The database is built entirely from versioned Alembic migrations, and CI rebuilds it from scratch on every pull request.
- **Saved recipes will be copies.** When sharing arrives, saving a friend's recipe will create your own copy with credit to the original author, so it survives if they delete theirs.
- **Uploaded photos are never trusted.** Every upload is checked with Pillow, resized, and re-saved as a new JPEG under a random name, which also removes hidden metadata like GPS location.
