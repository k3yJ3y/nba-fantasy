from database.ingestion_run_repository import IngestionRunRepository
from domain.enums import IngestionJobId
from domain.records import JobParameters
from jobs.base import IngestionJob, JobResult
from services.games_service import GamesService
from services.teams_service import TeamsService


class SyncScheduleJob(IngestionJob):
    def __init__(
        self,
        run_repository: IngestionRunRepository,
        teams_service: TeamsService,
        games_service: GamesService,
    ):
        super().__init__(IngestionJobId.SYNC_SCHEDULE, run_repository)
        self._teams_service = teams_service
        self._games_service = games_service

    def perform(self, parameters: JobParameters) -> JobResult:
        season_id = parameters.require_season_id()
        self._teams_service.ensure_teams()
        written = self._games_service.sync_schedule(season_id)
        return JobResult(rows_read=written, rows_written=written)
