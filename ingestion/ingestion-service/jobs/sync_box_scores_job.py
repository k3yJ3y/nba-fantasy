from database.ingestion_run_repository import IngestionRunRepository
from domain.enums import IngestionJobId
from domain.records import JobParameters
from jobs.base import IngestionJob, JobResult
from services.games_service import GamesService
from services.stats_service import GameStatsService
from services.teams_service import TeamsService


class SyncBoxScoresJob(IngestionJob):
    def __init__(
        self,
        run_repository: IngestionRunRepository,
        teams_service: TeamsService,
        games_service: GamesService,
        game_stats_service: GameStatsService,
    ):
        super().__init__(IngestionJobId.SYNC_BOX_SCORES, run_repository)
        self._teams_service = teams_service
        self._games_service = games_service
        self._game_stats_service = game_stats_service

    def perform(self, parameters: JobParameters) -> JobResult:
        season_id = parameters.require_season_id()
        self._teams_service.ensure_teams()
        self._games_service.ensure_schedule(season_id)
        rows_read, rows_written = self._game_stats_service.sync_season(season_id)
        return JobResult(rows_read=rows_read, rows_written=rows_written)
