from database.repositories import NbaRepository
from domain.records import PlayerSeasonStatsSummary, PlayerSummary


class PlayerService:
    def __init__(self, repository: NbaRepository):
        self._repository = repository

    def list_players(
        self, team_id: int | None = None, season_id: str | None = None
    ) -> list[PlayerSummary]:
        return self._repository.list_players(team_id, season_id)

    def list_season_stats(
        self, season_id: str
    ) -> list[PlayerSeasonStatsSummary]:
        return self._repository.list_player_season_stats(season_id)