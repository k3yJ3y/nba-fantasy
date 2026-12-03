from clients.nba_stats_client import NbaStatsClient
from domain.records import PlayerRecord, PlayerRosterRecord, RosterEntryRecord, TeamRecord
from database.repositories import NbaRepository
from services.data_mapping import season_years


class TeamsService:
    def __init__(self, nba_client: NbaStatsClient, repository: NbaRepository):
        self._nba_client = nba_client
        self._repository = repository

    def sync_teams(self) -> int:
        teams = self._nba_client.get_teams()
        rows = [
            TeamRecord(
                id=team.id,
                full_name=team.full_name,
                abbreviation=team.abbreviation,
                nickname=team.nickname,
                city=team.city,
                state=team.state,
                year_founded=team.year_founded,
                is_nba=True,
            )
            for team in teams
        ]
        return self._repository.upsert_teams(rows)

    def ensure_teams(self) -> None:
        if not self._repository.get_team_ids():
            self.sync_teams()

    def sync_rosters(self, season_id: str) -> int:
        season_years(season_id)
        self._repository.ensure_season(season_id)
        team_ids = self._repository.get_team_ids()
        if not team_ids:
            self.sync_teams()
            team_ids = self._repository.get_team_ids()

        rows_written = 0
        for team_id in team_ids:
            roster = self._nba_client.get_roster(team_id, season_id)
            entries: list[RosterEntryRecord] = []
            for player in roster:
                entries.append(
                    RosterEntryRecord(
                        player=PlayerRecord(
                            id=player.player_id,
                            full_name=player.player,
                            slug=player.player_slug,
                            birth_date=player.birth_date,
                            height=player.height,
                            weight=player.weight,
                            school=player.school,
                        ),
                        roster=PlayerRosterRecord(
                            player_id=player.player_id,
                            team_id=player.team_id,
                            season_id=season_id,
                            jersey_number=player.number,
                            position=player.position,
                            height=player.height,
                            weight=player.weight,
                            age=player.age,
                            experience=player.experience,
                            school=player.school,
                        ),
                    )
                )
            rows_written += self._repository.upsert_roster(
                season_id, team_id, entries
            )
        return rows_written
