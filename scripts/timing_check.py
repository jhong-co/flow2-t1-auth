import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from statistics import median


temporary_directory = Path(tempfile.mkdtemp(prefix="auth-timing-"))
client = None
client_entered = False
engine = None

try:
    os.environ["JWT_SECRET"] = "timing-check-fixed-test-secret"
    os.environ["DATABASE_URL"] = f"sqlite:///{temporary_directory / 'timing.sqlite3'}"

    repository_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(repository_root))

    from fastapi.testclient import TestClient

    from backend.db import engine as application_engine
    from backend.main import create_app
    from backend.rate_limit import rate_limiter

    engine = application_engine
    client = TestClient(create_app())
    client.__enter__()
    client_entered = True

    registration = client.post(
        "/register",
        json={"email": "timing@example.com", "password": "Secret123"},
    )
    if registration.status_code != 201:
        raise RuntimeError(
            f"Registration failed: expected HTTP 201, got HTTP {registration.status_code}"
        )

    warmup_requests = [
        {"email": "missing-warmup@example.com", "password": "Wrong123"},
        {"email": "timing@example.com", "password": "Wrong123"},
    ]
    for payload in warmup_requests:
        rate_limiter.clear()
        warmup = client.post("/login", json=payload)
        if warmup.status_code != 401:
            raise RuntimeError(
                f"Warm-up login failed: expected HTTP 401, got HTTP {warmup.status_code}"
            )

    def measure(payload: dict[str, str]) -> float:
        durations: list[float] = []
        for attempt in range(15):
            rate_limiter.clear()
            started = time.perf_counter()
            response = client.post("/login", json=payload)
            elapsed = time.perf_counter() - started
            if response.status_code != 401:
                raise RuntimeError(
                    "Measured login attempt "
                    f"{attempt + 1}/15 expected HTTP 401, got HTTP {response.status_code}; "
                    "the rate limiter may not have been cleared"
                )
            durations.append(elapsed)
        return median(durations) * 1000

    unknown_email_median_ms = measure(
        {"email": "missing@example.com", "password": "Wrong123"}
    )
    wrong_password_median_ms = measure(
        {"email": "timing@example.com", "password": "Wrong123"}
    )
    absolute_difference_ms = abs(unknown_email_median_ms - wrong_password_median_ms)

    print(f"{'non-existent email':<32}{unknown_email_median_ms:>8.1f} ms")
    print(f"{'existing email, wrong password':<32}{wrong_password_median_ms:>8.1f} ms")
    print(f"{'absolute difference':<32}{absolute_difference_ms:>8.1f} ms")
finally:
    try:
        if client is not None:
            if client_entered:
                client.__exit__(None, None, None)
            else:
                client.close()
    finally:
        try:
            if engine is not None:
                engine.dispose()
        finally:
            shutil.rmtree(temporary_directory, ignore_errors=True)
