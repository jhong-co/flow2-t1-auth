# Task 1: Registration and Login

Small FastAPI + NiceGUI authentication application with SQLite storage.

## Requirements

- Python 3.11 or newer (Python 3.13 is used in CI).

## Installation

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS/Linux, activate the environment with:

```bash
source .venv/bin/activate
```

Copy the example environment file and edit `.env` if needed:

```powershell
Copy-Item .env.example .env
```

Do not commit `.env` or real secrets.

## Run the application

Open two terminals and activate the virtual environment in both.

Terminal 1 — API:

```text
uvicorn backend.main:app --reload --port 8000
```

Terminal 2 — UI:

```text
python -m frontend.main
```

Open <http://127.0.0.1:8080> in your browser.

## Run the tests

```text
pytest
```

Expected result: `28 passed`.

## Scenario -> test mapping

| Scenario | Test |
|---|---|
| Valid registration creates a user with a safe password hash | `test_s1_register_returns_safe_user_and_stores_argon2id_hash` |
| Duplicate registration returns 409 without creating a duplicate | `test_s2_duplicate_register_returns_409_without_duplicate` |
| Invalid registration returns 400 with field errors | `test_s3_invalid_registration_returns_400_with_offending_field` |
| Correct login returns a token and expiry | `test_s4_login_returns_token_with_expected_expiry` |
| Wrong credentials return a generic 401 | `test_s5_wrong_password_and_unknown_email_have_identical_401_bodies` |
| Password hash verification succeeds for the correct password | `test_s6_password_hash_round_trip_verifies_correct_and_rejects_wrong_password` |

## API endpoints

| Method | Endpoint | Purpose | Success |
|---|---|---|---|
| POST | `/register` | Create an account | 201 |
| POST | `/login` | Sign in and receive a JWT | 200 |
| GET | `/me` | Get the authenticated user | 200 |
| GET | `/health` | Check that the API is running | 200 |

Authentication endpoints return 400 for validation errors, 401 for invalid credentials or tokens, 409 for duplicate email addresses, and 429 when login attempts are locked out.

## Story point estimation

| Factor | Your Assessment |
|---|---|
| Complexity | Not too complex |
| Effort | Medium, it requieres to define not functional requirements which could affect development |
| Uncertainty / Risk | Because I'm a Data Scientist the only programming language I know is Python. Complete all the task is difficult and there are many risks at the moment to define designs and libraries to use |
| Your Estimate | 5 |
| Rationale | It's not a complex task but try to complete in one language could be hard |

See the [design notes](docs/design-notes.md) for implementation decisions and limitations.
