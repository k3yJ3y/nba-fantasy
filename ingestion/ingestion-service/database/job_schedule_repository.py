from collections.abc import Sequence
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from database.models import JobSchedule
from database.session import Database
from domain.enums import IngestionJobId
from domain.records import JobScheduleRecord


class JobScheduleRepository:
    def __init__(self, database: Database):
        self._sessions = database.session_factory

    def ensure_defaults(self, schedules: Sequence[JobScheduleRecord]) -> None:
        if not schedules:
            return
        values = [schedule.model_dump(mode="python") for schedule in schedules]
        statement = insert(JobSchedule).values(values).on_conflict_do_nothing(
            index_elements=[JobSchedule.job_id]
        )
        with self._sessions.begin() as session:
            session.execute(statement)

    def list_all(self) -> list[JobScheduleRecord]:
        with self._sessions() as session:
            rows = session.scalars(select(JobSchedule).order_by(JobSchedule.job_id))
            return [
                JobScheduleRecord(
                    job_id=IngestionJobId(row.job_id),
                    enabled=row.enabled,
                    cron_expression=row.cron_expression,
                    timezone=row.timezone,
                )
                for row in rows
            ]

    def set_schedule(
        self,
        job_id: IngestionJobId,
        cron_expression: str,
        timezone_name: str,
    ) -> None:
        statement = insert(JobSchedule).values(
            job_id=job_id.value,
            enabled=True,
            cron_expression=cron_expression,
            timezone=timezone_name,
        )
        statement = statement.on_conflict_do_update(
            index_elements=[JobSchedule.job_id],
            set_={
                "enabled": True,
                "cron_expression": statement.excluded.cron_expression,
                "timezone": statement.excluded.timezone,
                "updated_at": func.now(),
            },
        )
        with self._sessions.begin() as session:
            session.execute(statement)

    def set_enabled(self, job_id: IngestionJobId, enabled: bool) -> None:
        with self._sessions.begin() as session:
            schedule = session.get(JobSchedule, job_id.value)
            if schedule is None:
                raise LookupError(f"Unknown job schedule: {job_id.value}")
            schedule.enabled = enabled
            schedule.updated_at = datetime.now(timezone.utc)
