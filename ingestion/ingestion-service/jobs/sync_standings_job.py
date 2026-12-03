from database.ingestion_run_repository import IngestionRunRepository
from domain.enums import IngestionJobId
from domain.records import JobParameters
from jobs.base import IngestionJob, JobResult
from services.standings_service import StandingsService
from services.teams_service import TeamsService


class SyncStandingsJob(IngestionJob):
    def __init__(
        self,
        run_repository: IngestionRunRepository,
        teams_service: TeamsService,
        standings_service: StandingsService,
    ):
        super().__init__(IngestionJobId.SYNC_STANDINGS, run_repository)
        self._teams_service = teams_service
        self._standings_service = standings_service

    def perform(self, parameters: JobParameters) -> JobResult:
        season_id = parameters.require_season_id()
        self._teams_service.ensure_teams()
        written = self._standings_service.sync(season_id)
        return JobResult(rows_read=written, rows_written=written)
