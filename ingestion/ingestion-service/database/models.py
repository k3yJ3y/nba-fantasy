from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from domain.enums import GameType, SeasonType

class Base(DeclarativeBase):
    pass


class Season(Base):
    __tablename__ = "seasons"

    id: Mapped[str] = mapped_column(String(7), primary_key=True)
    start_year: Mapped[int] = mapped_column(Integer, nullable=False)
    end_year: Mapped[int] = mapped_column(Integer, nullable=False)


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    abbreviation: Mapped[str] = mapped_column(String(5), nullable=False)
    nickname: Mapped[str] = mapped_column(String(50), nullable=False)
    city: Mapped[str] = mapped_column(String(60), nullable=False)
    state: Mapped[str | None] = mapped_column(String(60))
    year_founded: Mapped[int | None] = mapped_column(Integer)
    is_nba: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class TeamSeason(Base):
    __tablename__ = "team_seasons"

    team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True
    )
    season_id: Mapped[str] = mapped_column(
        ForeignKey("seasons.id", ondelete="CASCADE"), primary_key=True
    )
    conference: Mapped[str | None] = mapped_column(String(20))
    division: Mapped[str | None] = mapped_column(String(30))


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str | None] = mapped_column(String(120))
    birth_date: Mapped[date | None] = mapped_column(Date)
    height: Mapped[str | None] = mapped_column(String(10))
    weight: Mapped[str | None] = mapped_column(String(10))
    school: Mapped[str | None] = mapped_column(String(120))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class PlayerRoster(Base):
    __tablename__ = "player_rosters"

    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), primary_key=True
    )
    team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True
    )
    season_id: Mapped[str] = mapped_column(
        ForeignKey("seasons.id", ondelete="CASCADE"), primary_key=True
    )
    jersey_number: Mapped[str | None] = mapped_column(String(10))
    position: Mapped[str | None] = mapped_column(String(20))
    height: Mapped[str | None] = mapped_column(String(10))
    weight: Mapped[str | None] = mapped_column(String(10))
    age: Mapped[float | None] = mapped_column(Float)
    experience: Mapped[str | None] = mapped_column(String(10))
    school: Mapped[str | None] = mapped_column(String(120))


class Game(Base):
    __tablename__ = "games"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    season_id: Mapped[str] = mapped_column(
        ForeignKey("seasons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    game_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default=GameType.REGULAR_SEASON.value,
        server_default=text(f"'{GameType.REGULAR_SEASON.value}'"),
    )
    game_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    game_datetime_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    status: Mapped[int] = mapped_column(Integer, nullable=False)
    status_text: Mapped[str] = mapped_column(String(40), nullable=False)
    home_score: Mapped[int | None] = mapped_column(Integer)
    away_score: Mapped[int | None] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class PlayerGameStats(Base):
    __tablename__ = "player_game_stats"

    game_id: Mapped[str] = mapped_column(
        ForeignKey("games.id", ondelete="CASCADE"), primary_key=True
    )
    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), primary_key=True
    )
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False)
    minutes: Mapped[float | None] = mapped_column(Numeric(6, 2))
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rebounds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    offensive_rebounds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    defensive_rebounds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    assists: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    steals: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blocks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    turnovers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    personal_fouls: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    field_goals_made: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    field_goals_attempted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    three_pointers_made: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    three_pointers_attempted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    free_throws_made: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    free_throws_attempted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    plus_minus: Mapped[int | None] = mapped_column(Integer)
    played: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class TeamGameStats(Base):
    __tablename__ = "team_game_stats"

    game_id: Mapped[str] = mapped_column(
        ForeignKey("games.id", ondelete="CASCADE"), primary_key=True
    )
    team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True
    )
    minutes: Mapped[float | None] = mapped_column(Numeric(6, 2))
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rebounds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    offensive_rebounds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    defensive_rebounds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    assists: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    steals: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blocks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    turnovers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    personal_fouls: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    field_goals_made: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    field_goals_attempted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    three_pointers_made: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    three_pointers_attempted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    free_throws_made: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    free_throws_attempted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    plus_minus: Mapped[int | None] = mapped_column(Integer)


class PlayerSeasonStats(Base):
    __tablename__ = "player_season_stats"

    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), primary_key=True
    )
    season_id: Mapped[str] = mapped_column(
        ForeignKey("seasons.id", ondelete="CASCADE"), primary_key=True
    )
    season_type: Mapped[str] = mapped_column(
        String(30), primary_key=True, default=SeasonType.REGULAR.value
    )
    games_played: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    minutes_per_game: Mapped[float | None] = mapped_column(Numeric(6, 2))
    points_per_game: Mapped[float | None] = mapped_column(Numeric(6, 2))
    rebounds_per_game: Mapped[float | None] = mapped_column(Numeric(6, 2))
    assists_per_game: Mapped[float | None] = mapped_column(Numeric(6, 2))
    three_pointers_per_game: Mapped[float | None] = mapped_column(Numeric(6, 2))
    steals_per_game: Mapped[float | None] = mapped_column(Numeric(6, 2))
    blocks_per_game: Mapped[float | None] = mapped_column(Numeric(6, 2))
    turnovers_per_game: Mapped[float | None] = mapped_column(Numeric(6, 2))
    field_goal_percentage: Mapped[float | None] = mapped_column(Numeric(6, 4))
    three_point_percentage: Mapped[float | None] = mapped_column(Numeric(6, 4))
    free_throw_percentage: Mapped[float | None] = mapped_column(Numeric(6, 4))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class TeamStanding(Base):
    __tablename__ = "team_standings"

    team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True
    )
    season_id: Mapped[str] = mapped_column(
        ForeignKey("seasons.id", ondelete="CASCADE"), primary_key=True
    )
    season_type: Mapped[str] = mapped_column(
        String(30), primary_key=True, default=SeasonType.REGULAR.value
    )
    conference: Mapped[str | None] = mapped_column(String(20))
    conference_rank: Mapped[int | None] = mapped_column(Integer)
    conference_record: Mapped[str | None] = mapped_column(String(20))
    division: Mapped[str | None] = mapped_column(String(30))
    division_rank: Mapped[int | None] = mapped_column(Integer)
    division_record: Mapped[str | None] = mapped_column(String(20))
    wins: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    losses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    win_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    games_back: Mapped[float | None] = mapped_column(Float)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    job_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rows_read: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rows_written: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text)
    parameters: Mapped[dict[str, str] | None] = mapped_column(JSON)


class JobSchedule(Base):
    __tablename__ = "job_schedules"

    job_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    cron_expression: Mapped[str] = mapped_column(String(100), nullable=False)
    timezone: Mapped[str] = mapped_column(String(80), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
