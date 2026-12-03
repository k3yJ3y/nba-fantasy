from database.ingestion_run_repository import IngestionRunRepository
from domain.enums import IngestionJobId
from domain.records import JobParameters
from jobs.base import IngestionJob, JobResult
from services.teams_service import TeamsService


class SyncRostersJob(IngestionJob):
    def __init__(
        self,
        run_repository: IngestionRunRepository,
        teams_service: TeamsService,
    ):
        super().__init__(IngestionJobId.SYNC_ROSTERS, run_repository)
        self._teams_service = teams_service

    def perform(self, parameters: JobParameters) -> JobResult:
        season_id = parameters.require_season_id()
        written = self._teams_service.sync_rosters(season_id)
        return JobResult(rows_read=written, rows_written=written)
