from clients.nba_stats_client import NbaStatsClient
from domain.enums import SeasonType
from domain.records import TeamStandingRecord
from database.repositories import NbaRepository
from services.data_mapping import season_years


class StandingsService:
    def __init__(self, nba_client: NbaStatsClient, repository: NbaRepository):
        self._nba_client = nba_client
        self._repository = repository

    def sync(self, season_id: str) -> int:
        season_years(season_id)
        self._repository.ensure_season(season_id)
        standings = [
            TeamStandingRecord(
                team_id=item.team_id,
                season_id=season_id,
                season_type=SeasonType.REGULAR,
                conference=item.conference,
                conference_rank=item.conference_rank,
                conference_record=item.conference_record,
                division=item.division,
                division_rank=item.division_rank,
                division_record=item.division_record,
                wins=item.wins,
                losses=item.losses,
                win_percentage=item.win_percentage,
                games_back=item.games_back,
            )
            for item in self._nba_client.get_standings(season_id)
        ]
        return self._repository.upsert_standings(standings)
