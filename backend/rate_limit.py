from threading import Lock
import time

from backend.config import settings


class RateLimiter:
    def __init__(
        self,
        max_failed_logins: int | None = None,
        lockout_window_seconds: int | None = None,
    ) -> None:
        self.max_failed_logins = (
            settings.max_failed_logins if max_failed_logins is None else max_failed_logins
        )
        self.lockout_window_seconds = (
            settings.lockout_window_seconds
            if lockout_window_seconds is None
            else lockout_window_seconds
        )
        self._failures: dict[str, list[float]] = {}
        self._lock = Lock()

    def _recent_failures(self, email: str, now: float) -> list[float]:
        cutoff = now - self.lockout_window_seconds
        return [timestamp for timestamp in self._failures.get(email, []) if timestamp > cutoff]

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    def is_locked(self, email: str) -> bool:
        email = self._normalize_email(email)
        now = time.monotonic()
        with self._lock:
            recent = self._recent_failures(email, now)
            if recent:
                self._failures[email] = recent
            else:
                self._failures.pop(email, None)
            return len(recent) >= self.max_failed_logins

    def register_failure(self, email: str) -> None:
        email = self._normalize_email(email)
        now = time.monotonic()
        with self._lock:
            recent = self._recent_failures(email, now)
            recent.append(now)
            self._failures[email] = recent

    def reset(self, email: str) -> None:
        email = self._normalize_email(email)
        with self._lock:
            self._failures.pop(email, None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()


rate_limiter = RateLimiter()
