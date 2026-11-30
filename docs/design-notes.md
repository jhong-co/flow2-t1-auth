# Design notes

## Overview

This solution implements a small authentication slice with a FastAPI/SQLModel API, a NiceGUI front-end, SQLite persistence, and pytest coverage. The UI communicates with the API through `frontend/api_client.py`; it does not access the database directly.

## How the solution was created

The implementation was built in small layers:

1. Define environment-backed settings for the database, JWT, token expiry, and lockout limits.
2. Add the SQLModel `User` table with a unique, indexed email and a password-hash field.
3. Add Pydantic request/response schemas with email normalization and registration validation.
4. Add authentication routes for registration, login, and the authenticated `/me` endpoint.
5. Add Argon2id hashing, dummy-hash verification, HS256 JWT creation/decoding, and login-failure tracking.
6. Add the async front-end API client with timeout, bearer authentication, response normalization, and injectable transports.
7. Add NiceGUI register, login, redirect, protected-home, logout, and inline-validation flows.
8. Add API tests, NiceGUI user-simulation tests, and a GitHub Actions pytest workflow.

## Backend design

- `backend/main.py` creates the FastAPI application, initializes database tables during startup, and converts validation errors into HTTP 400 responses with an `errors` object.
- `backend/auth_routes.py` exposes `POST /register`, `POST /login`, and `GET /me`.
- `backend/db.py` creates the SQLModel engine from `DATABASE_URL` and supplies sessions through a dependency.
- `backend/schemas.py` normalizes email addresses by trimming and lowercasing them, validates email syntax, and enforces registration password rules.
- `backend/models.py` stores user IDs, normalized email addresses, Argon2id hashes, and creation timestamps.

## Authentication and security decisions

- Passwords are hashed with `argon2-cffi`'s Argon2id implementation. A new salt is generated for every password hash.
- The API never returns `password_hash` or `passwordHash`.
- JWTs use HS256, include `sub`, `iat`, and `exp` claims, and default to a 3600-second lifetime.
- JWT decoding explicitly allows only HS256.
- `JWT_SECRET`, `DATABASE_URL`, and operational limits are read from environment variables. A temporary development JWT secret is generated with a warning if `JWT_SECRET` is missing.
- Unknown-email and wrong-password logins return the same generic 401 message and both perform password-hash verification using a dummy hash when the email is unknown.
- Failed login attempts are tracked by normalized email and locked after the configured threshold.
- Authentication tests verify that passwords and tokens are not written to logs.

## Front-end design

- `frontend/main.py` loads `.env` before importing the API client.
- `/` redirects to `/home` when a stored token exists and otherwise redirects to `/login`.
- `/register` provides real-time email and password validation. `/login` only requires non-empty fields.
- Submit handlers validate both fields, disable the button, show a spinner, prevent repeated clicks, and display server-side errors.
- Login stores the token and email in `app.storage.user`; the UI does not use localStorage, browser JavaScript, or direct database access for authentication.
- `/home` calls `GET /me` and clears the stored session when the token is absent or rejected.
- `frontend/api_client.py` uses `httpx.AsyncClient`, a ten-second timeout, an `API_URL` environment variable, bearer authentication, and an injectable transport for tests.

## Testing and CI

The API tests use an in-memory SQLite database and clear the in-memory rate limiter between tests. The UI tests use NiceGUI's `user` simulation and connect the API client to the same in-memory FastAPI application through `httpx.ASGITransport`.

The workflow in `.github/workflows/tests.yml` runs on pushes and pull requests, uses Python 3.13, installs `requirements.txt`, and runs the complete pytest suite with `contents: read` permissions.

The verified local result is 28 passing tests. The `tests` GitHub Actions workflow on `feature/t1-auth` was also verified green.

## Known limitations

- JWTs are stateless and cannot be revoked before their expiry.
- Rate limiting is in memory, applies only within one process, is not shared between workers, and resets on restart.
- A missing production `JWT_SECRET` causes a temporary generated secret; restarting the application then invalidates previously issued tokens.
- The default SQLite database is suitable for local development, not a production deployment strategy.
- The CI workflow tests the application but does not deploy it or publish artifacts.
