from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from domain.enums import GameType, IngestionJobId, JobRunStatus, SeasonType


class DomainRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")


class JobParameters(DomainRecord):
    season_id: str | None = None

    def require_season_id(self) -> str:
        if self.season_id is None:
            raise ValueError("This job requires a season_id")
        return self.season_id


class SeasonRecord(DomainRecord):
    id: str
    start_year: int
    end_year: int


class TeamSeasonRecord(DomainRecord):
    team_id: int
    season_id: str
    conference: str | None = None
    division: str | None = None


class TeamRecord(DomainRecord):
    id: int
    full_name: str
    abbreviation: str
    nickname: str
    city: str
    state: str | None
    year_founded: int | None
    is_nba: bool = True


class PlayerRecord(DomainRecord):
    id: int
    full_name: str
    slug: str | None = None
    birth_date: date | None = None
    height: str | None = None
    weight: str | None = None
    school: str | None = None


class PlayerRosterRecord(DomainRecord):
    player_id: int
    team_id: int
    season_id: str
    jersey_number: str | None = None
    position: str | None = None
    height: str | None = None
    weight: str | None = None
    age: float | None = None
    experience: str | None = None
    school: str | None = None


class RosterEntryRecord(DomainRecord):
    player: PlayerRecord
    roster: PlayerRosterRecord


class GameRecord(DomainRecord):
    id: str
    season_id: str
    game_type: GameType
    game_date: date
    game_datetime_utc: datetime | None = None
    home_team_id: int
    away_team_id: int
    status: int
    status_text: str
    home_score: int | None = None
    away_score: int | None = None


class GameStatFields(DomainRecord):
    minutes: float | None = None
    points: int = 0
    rebounds: int = 0
    offensive_rebounds: int = 0
    defensive_rebounds: int = 0
    assists: int = 0
    steals: int = 0
    blocks: int = 0
    turnovers: int = 0
    personal_fouls: int = 0
    field_goals_made: int = 0
    field_goals_attempted: int = 0
    three_pointers_made: int = 0
    three_pointers_attempted: int = 0
    free_throws_made: int = 0
    free_throws_attempted: int = 0
    plus_minus: int | None = None


class PlayerGameStatsRecord(GameStatFields):
    game_id: str
    player_id: int
    team_id: int
    played: bool


class TeamGameStatsRecord(GameStatFields):
    game_id: str
    team_id: int


class PlayerSeasonStatsRecord(DomainRecord):
    player_id: int
    season_id: str
    season_type: SeasonType = SeasonType.REGULAR
    games_played: int
    minutes_per_game: float | None = None
    points_per_game: float | None = None
    rebounds_per_game: float | None = None
    assists_per_game: float | None = None
    three_pointers_per_game: float | None = None
    steals_per_game: float | None = None
    blocks_per_game: float | None = None
    turnovers_per_game: float | None = None
    field_goal_percentage: float | None = None
    three_point_percentage: float | None = None
    free_throw_percentage: float | None = None


class TeamStandingRecord(DomainRecord):
    team_id: int
    season_id: str
    season_type: SeasonType = SeasonType.REGULAR
    conference: str | None = None
    conference_rank: int | None = None
    conference_record: str | None = None
    division: str | None = None
    division_rank: int | None = None
    division_record: str | None = None
    wins: int
    losses: int
    win_percentage: float
    games_back: float | None = None


class TeamSummary(DomainRecord):
    id: int
    full_name: str
    abbreviation: str
    city: str


class PlayerSummary(DomainRecord):
    id: int
    full_name: str
    team_id: int | None = None
    abbreviation: str | None = None
    season_id: str | None = None
    position: str | None = None
    jersey_number: str | None = None


class StandingSummary(DomainRecord):
    abbreviation: str
    conference: str | None = None
    division: str | None = None
    wins: int
    losses: int
    win_percentage: float
    conference_rank: int | None = None
    division_rank: int | None = None


class GameSummary(DomainRecord):
    id: str
    game_date: date
    game_type: GameType
    game_datetime_utc: datetime | None = None
    home_team_id: int
    away_team_id: int
    status_text: str
    home_score: int | None = None
    away_score: int | None = None


class PlayerSeasonStatsSummary(DomainRecord):
    id: int
    full_name: str
    games_played: int
    minutes_per_game: float | None = None
    points_per_game: float | None = None
    rebounds_per_game: float | None = None
    assists_per_game: float | None = None
    three_pointers_per_game: float | None = None
    steals_per_game: float | None = None
    blocks_per_game: float | None = None
    turnovers_per_game: float | None = None
    field_goal_percentage: float | None = None
    three_point_percentage: float | None = None
    free_throw_percentage: float | None = None


class IngestionRunSummary(DomainRecord):
    id: UUID
    job_id: IngestionJobId
    status: JobRunStatus
    started_at: datetime
    finished_at: datetime | None = None
    rows_read: int
    rows_written: int
    error_message: str | None = None


class JobScheduleRecord(DomainRecord):
    job_id: IngestionJobId
    enabled: bool
    cron_expression: str
    timezone: str
