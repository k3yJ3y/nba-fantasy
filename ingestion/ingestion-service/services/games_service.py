import logging

from clients.nba_stats_client import NbaStatsClient
from domain.enums import GameStatus, GameType
from domain.records import GameRecord, TeamRecord
from database.repositories import NbaRepository
from services.data_mapping import as_date, as_datetime, season_years

logger = logging.getLogger(__name__)


class GamesService:
    def __init__(self, nba_client: NbaStatsClient, repository: NbaRepository):
        self._nba_client = nba_client
        self._repository = repository

    def sync_schedule(self, season_id: str) -> int:
        season_years(season_id)
        self._repository.ensure_season(season_id)
        games_by_id: dict[str, GameRecord] = {}
        unknown_teams: dict[int, TeamRecord] = {}
        known_team_ids = set(self._repository.get_all_team_ids())
        skipped_unassigned_games = 0
        for item in self._nba_client.get_schedule(season_id):
            status = item.game_status
            home_team_id = item.home_team_id
            away_team_id = item.away_team_id
            if home_team_id <= 0 or away_team_id <= 0:
                skipped_unassigned_games += 1
                continue
            if home_team_id not in known_team_ids:
                unknown_teams[home_team_id] = self._external_team(
                    home_team_id,
                    item.home_team_city,
                    item.home_team_name,
                    item.home_team_tricode,
                )
            if away_team_id not in known_team_ids:
                unknown_teams[away_team_id] = self._external_team(
                    away_team_id,
                    item.away_team_city,
                    item.away_team_name,
                    item.away_team_tricode,
                )
            games_by_id[item.game_id] = GameRecord(
                id=item.game_id,
                season_id=season_id,
                game_type=GameType.from_game_id(item.game_id),
                game_date=as_date(item.game_date_est or item.game_date_utc),
                game_datetime_utc=as_datetime(item.game_datetime_utc),
                home_team_id=home_team_id,
                away_team_id=away_team_id,
                status=status,
                status_text=item.game_status_text or "",
                home_score=(
                    item.home_team_score
                    if status == GameStatus.FINAL
                    else None
                ),
                away_score=(
                    item.away_team_score
                    if status == GameStatus.FINAL
                    else None
                ),
            )
        if skipped_unassigned_games:
            logger.warning(
                "Skipped %s unassigned games while syncing the %s schedule",
                skipped_unassigned_games,
                season_id,
            )
        self._repository.upsert_teams(list(unknown_teams.values()))
        return self._repository.upsert_games(list(games_by_id.values()))

    def ensure_schedule(self, season_id: str) -> None:
        if not self._repository.has_games(season_id):
            self.sync_schedule(season_id)

    @staticmethod
    def _external_team(
        team_id: int,
        city: str | None,
        name: str | None,
        tricode: str | None,
    ) -> TeamRecord:
        clean_city = (city or "").strip()
        clean_name = (name or "").strip()
        clean_tricode = (tricode or "").strip()
        return TeamRecord(
            id=team_id,
            full_name=clean_name or f"{clean_city} {clean_tricode}".strip(),
            abbreviation=clean_tricode or f"X{str(team_id)[-4:]}",
            nickname=clean_name or clean_tricode or str(team_id),
            city=clean_city or "Unknown",
            state=None,
            year_founded=None,
            is_nba=False,
        )
