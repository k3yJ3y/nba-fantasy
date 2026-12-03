from clients.nba_stats_client import NbaStatsClient
from database.ingestion_run_repository import IngestionRunRepository
from database.repositories import NbaRepository
from database.session import Database
from domain.enums import IngestionJobId
from domain.records import JobParameters
from jobs.base import IngestionJob
from jobs.sync_box_scores_job import SyncBoxScoresJob
from jobs.sync_rosters_job import SyncRostersJob
from jobs.sync_schedule_job import SyncScheduleJob
from jobs.sync_standings_job import SyncStandingsJob
from jobs.sync_teams_job import SyncTeamsJob
from services.games_service import GamesService
from services.query_service import QueryService
from services.season_calendar import SeasonCalendar
from services.standings_service import StandingsService
from services.stats_service import GameStatsService
from services.teams_service import TeamsService
from settings import Settings


class NbaService:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings.from_environment()
        self.database = Database(self.settings)
        self.nba_client = NbaStatsClient(
            request_interval_seconds=self.settings.nba_request_interval_seconds
        )
        self.repository = NbaRepository(self.database)
        run_repository = IngestionRunRepository(self.database)
        self.queries = QueryService(self.repository, run_repository)

        teams_service = TeamsService(self.nba_client, self.repository)
        games_service = GamesService(self.nba_client, self.repository)
        game_stats_service = GameStatsService(self.nba_client, self.repository)
        standings_service = StandingsService(self.nba_client, self.repository)

        self.jobs: dict[IngestionJobId, IngestionJob] = {
            IngestionJobId.SYNC_TEAMS: SyncTeamsJob(run_repository, teams_service),
            IngestionJobId.SYNC_ROSTERS: SyncRostersJob(run_repository, teams_service),
            IngestionJobId.SYNC_SCHEDULE: SyncScheduleJob(
                run_repository, teams_service, games_service
            ),
            IngestionJobId.SYNC_BOX_SCORES: SyncBoxScoresJob(
                run_repository,
                teams_service,
                games_service,
                game_stats_service,
            ),
            IngestionJobId.SYNC_STANDINGS: SyncStandingsJob(
                run_repository, teams_service, standings_service
            ),
        }

    @property
    def current_season(self) -> str:
        return SeasonCalendar.current_season()

    def setup(self, seasons: list[str] | None = None) -> None:
        seasons = seasons or SeasonCalendar.recent_seasons(2)
        self.jobs[IngestionJobId.SYNC_TEAMS].execute()
        for season in seasons:
            parameters = JobParameters(season_id=season)
            self.jobs[IngestionJobId.SYNC_ROSTERS].execute(parameters)
            self.jobs[IngestionJobId.SYNC_SCHEDULE].execute(parameters)
            self.jobs[IngestionJobId.SYNC_BOX_SCORES].execute(parameters)
            self.jobs[IngestionJobId.SYNC_STANDINGS].execute(parameters)

    def sync_season(self, season: str) -> None:
        self.jobs[IngestionJobId.SYNC_TEAMS].execute()
        parameters = JobParameters(season_id=season)
        self.jobs[IngestionJobId.SYNC_ROSTERS].execute(parameters)
        self.jobs[IngestionJobId.SYNC_SCHEDULE].execute(parameters)
        self.jobs[IngestionJobId.SYNC_BOX_SCORES].execute(parameters)
        self.jobs[IngestionJobId.SYNC_STANDINGS].execute(parameters)

    def close(self) -> None:
        self.database.dispose()
