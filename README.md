# Healthcare Backend (Django + DRF + PostgreSQL)

A REST API where users register, log in with JWT, and manage patients, doctors and
patient–doctor assignments.

**Stack:** Django 5.1 · Django REST Framework · djangorestframework-simplejwt · PostgreSQL (psycopg 3) · python-dotenv

## Project layout

```
config/      settings (all secrets from env vars), root URLs
core/        shared pieces: JSON error handler, base model, permissions, validators
accounts/    custom User (email login + name), register / login / refresh / me
patients/    Patient model + CRUD (scoped to the user who created them)
doctors/     Doctor model + CRUD (shared directory; only the creator may edit/delete)
mappings/    Patient ↔ Doctor assignments
tests/       API tests for every endpoint
postman_collection.json
```

## Setup

Requires Python 3.10+ and a local PostgreSQL server.

```bash
# 1. Install and start PostgreSQL (macOS / Homebrew example)
brew install postgresql@16
brew services start postgresql@16

# 2. Create the database and a user (use your own password)
psql postgres -c "CREATE USER healthcare WITH PASSWORD 'change-me' CREATEDB;"
psql postgres -c "CREATE DATABASE healthcare OWNER healthcare;"

# 3. Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 4. Configuration
cp .env.example .env      # then set DJANGO_SECRET_KEY and POSTGRES_PASSWORD

# 5. Database schema and run
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin/
python manage.py runserver
```

Generate a secret key with:
`python -c "import secrets; print(secrets.token_urlsafe(50))"`

### Environment variables

| Variable | Default | Notes |
|---|---|---|
| `DJANGO_SECRET_KEY` | — | **required** |
| `DJANGO_DEBUG` | `False` | |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | comma separated |
| `POSTGRES_DB` / `POSTGRES_USER` | `healthcare` | |
| `POSTGRES_PASSWORD` | — | **required** |
| `POSTGRES_HOST` / `POSTGRES_PORT` | `localhost` / `5432` | |
| `JWT_SIGNING_KEY` | `DJANGO_SECRET_KEY` | |
| `JWT_ACCESS_TOKEN_MINUTES` | `60` | |
| `JWT_REFRESH_TOKEN_DAYS` | `7` | |
| `API_PAGE_SIZE` | `20` | |

## Tests

```bash
python manage.py test tests
```

The test runner creates a throwaway `test_<db>` database, so the DB user needs `CREATEDB`.

## API

All endpoints except register/login/refresh need `Authorization: Bearer <access token>`.

### Authentication

| Method | URL | Body |
|---|---|---|
| POST | `/api/auth/register/` | `{"name", "email", "password"}` → user + `access` + `refresh` |
| POST | `/api/auth/login/` | `{"email", "password"}` → `access` + `refresh` + user |
| POST | `/api/auth/token/refresh/` | `{"refresh"}` → new `access` (extra) |
| GET | `/api/auth/me/` | current user (extra) |

Passwords go through Django's password validators (length, common, numeric, similarity).

### Patients — only the creating user can see or change them

| Method | URL |
|---|---|
| POST | `/api/patients/` |
| GET | `/api/patients/` (paginated) |
| GET / PUT / PATCH / DELETE | `/api/patients/<id>/` |

Fields: `name`, `date_of_birth` (YYYY-MM-DD, not in the future), `gender` (`male`/`female`/`other`),
`email`, `phone`, `address`, `medical_history`. Read only: `id`, `age`, `created_by`, `created_at`, `updated_at`.
Another user's patient returns 404.

### Doctors — visible to every authenticated user; only the creator can PUT/DELETE (403 otherwise)

| Method | URL |
|---|---|
| POST | `/api/doctors/` |
| GET | `/api/doctors/` (`?specialization=`, `?search=` name filters) |
| GET / PUT / PATCH / DELETE | `/api/doctors/<id>/` |

Fields: `name`, `specialization`, `email` (unique, case-insensitive), `phone`,
`years_of_experience` (0–70), `hospital`.

### Patient–doctor mappings

| Method | URL | Notes |
|---|---|---|
| POST | `/api/mappings/` | `{"patient": id, "doctor": id, "notes": ""}`; patient must be yours; no duplicates |
| GET | `/api/mappings/` | all mappings for your patients |
| GET | `/api/mappings/<patient_id>/` | doctors assigned to that patient (each with its `mapping_id`) |
| DELETE | `/api/mappings/<id>/` | `<id>` is the **mapping** id |

As the assignment specifies, `GET` and `DELETE` on `/api/mappings/<id>/` interpret the id differently
(patient id vs. mapping id). The GET response includes `mapping_id` for each doctor so a client can
delete it directly.

### Errors

Every error has the same shape:

```json
{
  "success": false,
  "status_code": 400,
  "message": "Validation failed.",
  "errors": {"date_of_birth": ["Date of birth cannot be in the future."]}
}
```

Status codes: 400 validation, 401 missing/invalid token or bad login, 403 not the creator,
404 not found or not yours, 500 unexpected (details are logged, never returned when `DEBUG=False`).

## Postman

Import `postman_collection.json`. Run **Auth → Register** (or **Login**) first; the tokens and the
ids of created records are stored in collection variables, so the remaining requests run in order.
