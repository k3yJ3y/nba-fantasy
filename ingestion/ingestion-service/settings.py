import os
from dataclasses import dataclass

from sqlalchemy.engine import URL

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_url: str
    scheduler_poll_seconds: int
    scheduler_default_timezone: str
    nba_request_interval_seconds: float

    @classmethod
    def from_environment(cls) -> "Settings":
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            database_url = URL.create(
                "postgresql+psycopg",
                username=os.getenv("POSTGRES_USER", "nba_fantasy"),
                password=os.getenv("POSTGRES_PASSWORD", "nba_fantasy_dev_only"),
                host=os.getenv("POSTGRES_HOST", "localhost"),
                port=int(os.getenv("POSTGRES_PORT", "5432")),
                database=os.getenv("POSTGRES_DB", "nba_fantasy"),
            ).render_as_string(hide_password=False)

        return cls(
            database_url=database_url,
            scheduler_poll_seconds=int(os.getenv("SCHEDULER_POLL_SECONDS", "15")),
            scheduler_default_timezone=os.getenv(
                "SCHEDULER_TIMEZONE", "America/New_York"
            ),
            nba_request_interval_seconds=float(
                os.getenv("NBA_REQUEST_INTERVAL_SECONDS", "0.8")
            ),
        )
