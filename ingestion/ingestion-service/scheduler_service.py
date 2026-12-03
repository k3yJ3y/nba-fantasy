import logging
from collections.abc import Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_MISSED, JobExecutionEvent
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import text

from database.job_schedule_repository import JobScheduleRepository
from domain.enums import IngestionJobId
from domain.records import JobParameters, JobScheduleRecord
from jobs.base import JobResult
from services.nba_service import NbaService
from services.season_calendar import SeasonCalendar

logger = logging.getLogger(__name__)


class SchedulerService:
    REFRESH_JOB_ID = "refresh-database-schedules"
    DEFAULT_SCHEDULES = (
        (IngestionJobId.SYNC_TEAMS, "0 5 * * 1"),
        (IngestionJobId.SYNC_ROSTERS, "30 5 * * *"),
        (IngestionJobId.SYNC_SCHEDULE, "0 6 * * *"),
        (IngestionJobId.SYNC_BOX_SCORES, "*/30 1-5 * * *"),
        (IngestionJobId.SYNC_STANDINGS, "15 7 * * *"),
    )
    ADVISORY_LOCK_ID = 268_420_126

    def __init__(self, nba_service: NbaService):
        self._nba_service = nba_service
        self._repository = JobScheduleRepository(nba_service.database)
        self._scheduler = BlockingScheduler(timezone="UTC")
        self._registered: dict[IngestionJobId, tuple[str, str]] = {}
        self._schedule_rows = [
            JobScheduleRecord(
                job_id=job_id,
                enabled=True,
                cron_expression=cron,
                timezone=nba_service.settings.scheduler_default_timezone,
            )
            for job_id, cron in self.DEFAULT_SCHEDULES
        ]

    def list_schedules(self) -> list[JobScheduleRecord]:
        self._repository.ensure_defaults(self._schedule_rows)
        return self._repository.list_all()

    def set_schedule(
        self,
        job_id: IngestionJobId,
        cron_expression: str,
        timezone_name: str,
    ) -> None:
        self._validate_schedule(job_id, cron_expression, timezone_name)
        self._repository.ensure_defaults(self._schedule_rows)
        self._repository.set_schedule(job_id, cron_expression, timezone_name)

    def set_enabled(self, job_id: IngestionJobId, enabled: bool) -> None:
        if job_id not in self._nba_service.jobs:
            raise ValueError(f"Unknown job: {job_id}")
        self._repository.ensure_defaults(self._schedule_rows)
        self._repository.set_enabled(job_id, enabled)

    def run_forever(self) -> None:
        lock_connection = self._nba_service.database.engine.connect()
        try:
            acquired = lock_connection.execute(
                text("SELECT pg_try_advisory_lock(:lock_id)"),
                {"lock_id": self.ADVISORY_LOCK_ID},
            ).scalar_one()
            if not acquired:
                raise RuntimeError(
                    "Another ingestion scheduler already holds the PostgreSQL lock"
                )

            self._repository.ensure_defaults(self._schedule_rows)
            self._refresh_schedules()
            self._scheduler.add_job(
                self._refresh_schedules,
                trigger="interval",
                seconds=self._nba_service.settings.scheduler_poll_seconds,
                id=self.REFRESH_JOB_ID,
                replace_existing=True,
                max_instances=1,
                coalesce=True,
            )
            self._scheduler.add_listener(
                self._on_job_event, EVENT_JOB_ERROR | EVENT_JOB_MISSED
            )
            logger.info("Starting ingestion scheduler")
            self._scheduler.start()
        finally:
            if self._scheduler.running:
                self._scheduler.shutdown(wait=True)
            try:
                lock_connection.execute(
                    text("SELECT pg_advisory_unlock(:lock_id)"),
                    {"lock_id": self.ADVISORY_LOCK_ID},
                )
            except Exception:
                logger.exception("Could not release scheduler advisory lock")
            lock_connection.close()
            self._nba_service.close()

    def _refresh_schedules(self) -> None:
        for schedule in self._repository.list_all():
            job_id = schedule.job_id
            if job_id not in self._nba_service.jobs:
                logger.error("Ignoring schedule for unregistered job %s", job_id)
                continue

            if not schedule.enabled:
                if job_id in self._registered:
                    self._scheduler.remove_job(job_id.value)
                    self._registered.pop(job_id, None)
                continue

            signature = (schedule.cron_expression, schedule.timezone)
            if self._registered.get(job_id) == signature:
                continue
            try:
                trigger = self._validate_schedule(
                    job_id,
                    schedule.cron_expression,
                    schedule.timezone,
                )
            except (ValueError, ZoneInfoNotFoundError):
                logger.exception("Invalid schedule for job %s", job_id)
                continue

            execute = self._execute_job(job_id)
            self._scheduler.add_job(
                execute,
                trigger=trigger,
                id=job_id.value,
                replace_existing=True,
                max_instances=1,
                coalesce=True,
                misfire_grace_time=3600,
            )
            self._registered[job_id] = signature
            logger.info(
                "Registered job %s on cron '%s' (%s)",
                job_id,
                schedule.cron_expression,
                schedule.timezone,
            )

    def _execute_job(self, job_id: IngestionJobId) -> Callable[[], JobResult]:
        def execute() -> JobResult:
            job = self._nba_service.jobs[job_id]
            if job_id == IngestionJobId.SYNC_TEAMS:
                return job.execute()
            return job.execute(
                JobParameters(season_id=SeasonCalendar.current_season())
            )

        return execute

    def _validate_schedule(
        self,
        job_id: IngestionJobId,
        cron_expression: str,
        timezone_name: str,
    ) -> CronTrigger:
        if job_id not in self._nba_service.jobs:
            raise ValueError(f"Unknown job: {job_id}")
        try:
            timezone = ZoneInfo(timezone_name)
        except ZoneInfoNotFoundError:
            raise
        return CronTrigger.from_crontab(cron_expression, timezone=timezone)

    @staticmethod
    def _on_job_event(event: JobExecutionEvent) -> None:
        if event.exception:
            logger.error(
                "Scheduled job %s failed",
                event.job_id,
                exc_info=(
                    type(event.exception),
                    event.exception,
                    event.exception.__traceback__,
                ),
            )
        else:
            logger.warning("Scheduled job %s missed its run time", event.job_id)
