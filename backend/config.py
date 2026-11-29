import os
import secrets
import warnings
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    jwt_secret: str
    database_url: str
    token_expires_seconds: int = 3600
    max_failed_logins: int = 5
    lockout_window_seconds: int = 900

    @classmethod
    def from_environment(cls) -> "Settings":
        jwt_secret = os.getenv("JWT_SECRET")
        if not jwt_secret:
            jwt_secret = secrets.token_urlsafe(32)
            warnings.warn(
                "JWT_SECRET is missing; generated a temporary development secret. "
                "Set JWT_SECRET before running outside development.",
                RuntimeWarning,
                stacklevel=2,
            )

        return cls(
            jwt_secret=jwt_secret,
            database_url=os.getenv("DATABASE_URL", "sqlite:///./app.db"),
            token_expires_seconds=int(os.getenv("TOKEN_EXPIRES_SECONDS", "3600")),
            max_failed_logins=int(os.getenv("MAX_FAILED_LOGINS", "5")),
            lockout_window_seconds=int(os.getenv("LOCKOUT_WINDOW_SECONDS", "900")),
        )


settings = Settings.from_environment()
