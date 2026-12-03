from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from settings import Settings


class Database:
    def __init__(self, settings: Settings):
        self.engine = create_engine(settings.database_url, pool_pre_ping=True)
        self.session_factory: sessionmaker[Session] = sessionmaker(
            bind=self.engine,
            autoflush=False,
            expire_on_commit=False,
        )

    def dispose(self) -> None:
        self.engine.dispose()
