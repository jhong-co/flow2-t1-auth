# AGENTS.md — rules for any AI coding agent working in this repo

Codex (and similar agents) read this file automatically. It is part of the
**reusable workflow**: copy it to any new Python project and adapt the "Project" section.

## Project
- Python >= 3.11. Back-end: FastAPI + SQLModel (SQLite). Front-end: NiceGUI (pure Python).
- Back-end code in `backend/`, UI in `frontend/`, tests in `tests/`.
- The UI talks to the back-end ONLY through the REST API (`frontend/api_client.py`).

## How to work
1. Before editing, state a short plan (files to touch, tests to add) and wait for approval.
2. Work on a feature branch, never on `main`. Never push or open a PR without showing the diff first.
3. Small steps: one endpoint or one concern per change, with its tests.
4. After every change run `pytest` and paste the summary line (e.g. `25 passed`).
5. If a requirement is ambiguous, ask instead of guessing. List assumptions explicitly.

## Security rules (non-negotiable)
- Passwords: Argon2id via `argon2-cffi` directly (per-user salt). Never plaintext, never reversible.
  Do not add `passlib`: its maintenance changed hands (1.7.4 in 2020, community fork 1.9.5 in
  Nov 2026), so check its current status on PyPI before proposing it.
- Never log passwords, tokens, hashes or full request bodies.
- Secrets come from environment variables (`.env`, never committed). No hard-coded secrets.
- Login failures return the same generic message for unknown email and wrong password,
  and must take comparable time (dummy hash verification).
- Every resource endpoint must check ownership (user A can never read/modify user B data).
- Responses never include `password_hash` / `passwordHash`.

## Definition of done
- All worksheet Given/When/Then scenarios have a named test (`test_s1_...`, `test_s2_...`).
- `pytest` green locally and in GitHub Actions.
- README updated (run instructions + estimation table).
