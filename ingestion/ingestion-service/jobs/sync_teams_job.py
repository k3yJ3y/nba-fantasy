from database.ingestion_run_repository import IngestionRunRepository
from domain.enums import IngestionJobId
from domain.records import JobParameters
from jobs.base import IngestionJob, JobResult
from services.teams_service import TeamsService


class SyncTeamsJob(IngestionJob):
    def __init__(
        self,
        run_repository: IngestionRunRepository,
        teams_service: TeamsService,
    ):
        super().__init__(IngestionJobId.SYNC_TEAMS, run_repository)
        self._teams_service = teams_service

    def perform(self, parameters: JobParameters) -> JobResult:
        written = self._teams_service.sync_teams()
        return JobResult(rows_read=written, rows_written=written)
