from typing import TypeAlias

from pydantic import BaseModel, ConfigDict, Field


class NbaStatsDto(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class ScheduleGameDto(NbaStatsDto):
    game_id: str = Field(alias="gameId")
    game_status: int = Field(alias="gameStatus")
    game_status_text: str | None = Field(default=None, alias="gameStatusText")
    game_date_est: str | None = Field(default=None, alias="gameDateEst")
    game_date_utc: str = Field(alias="gameDateUTC")
    game_datetime_utc: str | None = Field(default=None, alias="gameDateTimeUTC")
    home_team_id: int = Field(alias="homeTeam_teamId")
    home_team_name: str | None = Field(default=None, alias="homeTeam_teamName")
    home_team_city: str | None = Field(default=None, alias="homeTeam_teamCity")
    home_team_tricode: str | None = Field(
        default=None, alias="homeTeam_teamTricode"
    )
    home_team_score: int | None = Field(default=None, alias="homeTeam_score")
    away_team_id: int = Field(alias="awayTeam_teamId")
    away_team_name: str | None = Field(default=None, alias="awayTeam_teamName")
    away_team_city: str | None = Field(default=None, alias="awayTeam_teamCity")
    away_team_tricode: str | None = Field(
        default=None, alias="awayTeam_teamTricode"
    )
    away_team_score: int | None = Field(default=None, alias="awayTeam_score")


class GameStatsDto(NbaStatsDto):
    game_id: str = Field(alias="GAME_ID")
    minutes: float | int | str | None = Field(default=None, alias="MIN")
    points: int = Field(alias="PTS")
    rebounds: int = Field(alias="REB")
    offensive_rebounds: int = Field(alias="OREB")
    defensive_rebounds: int = Field(alias="DREB")
    assists: int = Field(alias="AST")
    steals: int = Field(alias="STL")
    blocks: int = Field(alias="BLK")
    turnovers: int = Field(alias="TOV")
    personal_fouls: int = Field(alias="PF")
    field_goals_made: int = Field(alias="FGM")
    field_goals_attempted: int = Field(alias="FGA")
    three_pointers_made: int = Field(alias="FG3M")
    three_pointers_attempted: int = Field(alias="FG3A")
    free_throws_made: int = Field(alias="FTM")
    free_throws_attempted: int = Field(alias="FTA")
    plus_minus: int | None = Field(default=None, alias="PLUS_MINUS")
    team_id: int = Field(alias="TEAM_ID")


class PlayerGameLogDto(GameStatsDto):
    player_id: int = Field(alias="PLAYER_ID")
    player_name: str = Field(alias="PLAYER_NAME")


TeamGameLogDto: TypeAlias = GameStatsDto


class StandingDto(NbaStatsDto):
    team_id: int = Field(alias="TeamID")
    conference: str | None = Field(default=None, alias="Conference")
    conference_rank: int | None = Field(default=None, alias="PlayoffRank")
    conference_record: str | None = Field(default=None, alias="ConferenceRecord")
    division: str | None = Field(default=None, alias="Division")
    division_rank: int | None = Field(default=None, alias="DivisionRank")
    division_record: str | None = Field(default=None, alias="DivisionRecord")
    wins: int = Field(alias="WINS")
    losses: int = Field(alias="LOSSES")
    win_percentage: float = Field(alias="WinPCT")
    games_back: float | None = Field(default=None, alias="ConferenceGamesBack")
