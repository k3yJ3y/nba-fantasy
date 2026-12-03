from clients.nba_stats_client import NbaStatsClient
from clients.nba_stats_dto import GameStatsDto
from domain.records import (
    GameStatFields,
    PlayerGameStatsRecord,
    PlayerRecord,
    TeamGameStatsRecord,
)
from database.repositories import NbaRepository
from services.data_mapping import minutes_as_float, season_years


class GameStatsService:
    def __init__(self, nba_client: NbaStatsClient, repository: NbaRepository):
        self._nba_client = nba_client
        self._repository = repository

    def sync_season(self, season_id: str) -> tuple[int, int]:
        season_years(season_id)
        self._repository.ensure_season(season_id)
        team_rows = self._nba_client.get_team_game_logs(season_id)
        player_rows = self._nba_client.get_player_game_logs(season_id)

        players_by_id = {
            row.player_id: PlayerRecord(id=row.player_id, full_name=row.player_name)
            for row in player_rows
        }
        team_stats = [
            self._team_stats(row.game_id, row.team_id, self._stat_fields(row))
            for row in team_rows
        ]
        player_stats = [
            self._player_stats(
                row.game_id,
                row.player_id,
                row.team_id,
                self._stat_fields(row),
            )
            for row in player_rows
        ]

        self._repository.upsert_players(list(players_by_id.values()))
        team_count = self._repository.upsert_team_game_stats(team_stats)
        player_count = self._repository.upsert_player_game_stats(player_stats)
        self._repository.refresh_player_season_stats(season_id)
        return len(team_rows) + len(player_rows), team_count + player_count

    @staticmethod
    def _stat_fields(row: GameStatsDto) -> GameStatFields:
        return GameStatFields(
            minutes=minutes_as_float(row.minutes),
            points=row.points,
            rebounds=row.rebounds,
            offensive_rebounds=row.offensive_rebounds,
            defensive_rebounds=row.defensive_rebounds,
            assists=row.assists,
            steals=row.steals,
            blocks=row.blocks,
            turnovers=row.turnovers,
            personal_fouls=row.personal_fouls,
            field_goals_made=row.field_goals_made,
            field_goals_attempted=row.field_goals_attempted,
            three_pointers_made=row.three_pointers_made,
            three_pointers_attempted=row.three_pointers_attempted,
            free_throws_made=row.free_throws_made,
            free_throws_attempted=row.free_throws_attempted,
            plus_minus=row.plus_minus,
        )

    @staticmethod
    def _team_stats(
        game_id: str,
        team_id: int,
        stats: GameStatFields,
    ) -> TeamGameStatsRecord:
        return TeamGameStatsRecord(
            game_id=game_id,
            team_id=team_id,
            minutes=stats.minutes,
            points=stats.points,
            rebounds=stats.rebounds,
            offensive_rebounds=stats.offensive_rebounds,
            defensive_rebounds=stats.defensive_rebounds,
            assists=stats.assists,
            steals=stats.steals,
            blocks=stats.blocks,
            turnovers=stats.turnovers,
            personal_fouls=stats.personal_fouls,
            field_goals_made=stats.field_goals_made,
            field_goals_attempted=stats.field_goals_attempted,
            three_pointers_made=stats.three_pointers_made,
            three_pointers_attempted=stats.three_pointers_attempted,
            free_throws_made=stats.free_throws_made,
            free_throws_attempted=stats.free_throws_attempted,
            plus_minus=stats.plus_minus,
        )

    @staticmethod
    def _player_stats(
        game_id: str,
        player_id: int,
        team_id: int,
        stats: GameStatFields,
    ) -> PlayerGameStatsRecord:
        return PlayerGameStatsRecord(
            game_id=game_id,
            player_id=player_id,
            team_id=team_id,
            minutes=stats.minutes,
            points=stats.points,
            rebounds=stats.rebounds,
            offensive_rebounds=stats.offensive_rebounds,
            defensive_rebounds=stats.defensive_rebounds,
            assists=stats.assists,
            steals=stats.steals,
            blocks=stats.blocks,
            turnovers=stats.turnovers,
            personal_fouls=stats.personal_fouls,
            field_goals_made=stats.field_goals_made,
            field_goals_attempted=stats.field_goals_attempted,
            three_pointers_made=stats.three_pointers_made,
            three_pointers_attempted=stats.three_pointers_attempted,
            free_throws_made=stats.free_throws_made,
            free_throws_attempted=stats.free_throws_attempted,
            plus_minus=stats.plus_minus,
            played=stats.minutes is not None and stats.minutes > 0,
        )
