from database.ingestion_run_repository import IngestionRunRepository
from database.repositories import NbaRepository
from domain.records import (
    GameSummary,
    IngestionRunSummary,
    PlayerSummary,
    StandingSummary,
    TeamSummary,
)
from services.player_service import PlayerService


class QueryService:
    def __init__(
        self,
        repository: NbaRepository,
        run_repository: IngestionRunRepository,
    ):
        self._repository = repository
        self._run_repository = run_repository
        self.players = PlayerService(repository)

    def teams(self) -> list[TeamSummary]:
        return self._repository.list_teams()

    def standings(self, season_id: str) -> list[StandingSummary]:
        return self._repository.list_standings(season_id)

    def games(self, season_id: str) -> list[GameSummary]:
        return self._repository.list_games(season_id)

    def recent_runs(self) -> list[IngestionRunSummary]:
        return self._run_repository.list_recent()
