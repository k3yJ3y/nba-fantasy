from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select

from database.models import IngestionRun
from database.session import Database
from domain.enums import IngestionJobId, JobRunStatus
from domain.records import IngestionRunSummary, JobParameters


class IngestionRunRepository:
    def __init__(self, database: Database):
        self._sessions = database.session_factory

    def start(
        self,
        job_id: IngestionJobId,
        parameters: JobParameters | None = None,
    ) -> UUID:
        run = IngestionRun(
            job_id=job_id.value,
            status=JobRunStatus.RUNNING.value,
            parameters=(
                {"season_id": parameters.season_id}
                if parameters and parameters.season_id
                else None
            ),
        )
        with self._sessions.begin() as session:
            session.add(run)
            session.flush()
            return run.id

    def finish(
        self,
        run_id: UUID,
        *,
        rows_read: int = 0,
        rows_written: int = 0,
    ) -> None:
        with self._sessions.begin() as session:
            run = session.get(IngestionRun, run_id)
            if run is None:
                raise LookupError(f"Ingestion run {run_id} does not exist")
            run.status = JobRunStatus.SUCCEEDED.value
            run.finished_at = datetime.now(timezone.utc)
            run.rows_read = rows_read
            run.rows_written = rows_written

    def fail(self, run_id: UUID, error_message: str) -> None:
        with self._sessions.begin() as session:
            run = session.get(IngestionRun, run_id)
            if run is None:
                raise LookupError(f"Ingestion run {run_id} does not exist")
            run.status = JobRunStatus.FAILED.value
            run.finished_at = datetime.now(timezone.utc)
            run.error_message = error_message[:4000]

    def list_recent(self, limit: int = 20) -> list[IngestionRunSummary]:
        with self._sessions() as session:
            rows = session.scalars(
                select(IngestionRun)
                .order_by(IngestionRun.started_at.desc())
                .limit(limit)
            )
            return [
                IngestionRunSummary(
                    id=row.id,
                    job_id=IngestionJobId(row.job_id),
                    status=JobRunStatus(row.status),
                    started_at=row.started_at,
                    finished_at=row.finished_at,
                    rows_read=row.rows_read,
                    rows_written=row.rows_written,
                    error_message=row.error_message,
                )
                for row in rows
            ]
