from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from database.models import (
    Base,
    Game,
    Player,
    PlayerGameStats,
    PlayerRoster,
    PlayerSeasonStats,
    Season,
    Team,
    TeamGameStats,
    TeamSeason,
    TeamStanding,
)
from database.session import Database
from domain.enums import SeasonType
from domain.records import (
    DomainRecord,
    GameRecord,
    GameSummary,
    PlayerGameStatsRecord,
    PlayerRecord,
    PlayerRosterRecord,
    PlayerSeasonStatsRecord,
    PlayerSeasonStatsSummary,
    PlayerSummary,
    RosterEntryRecord,
    SeasonRecord,
    StandingSummary,
    TeamGameStatsRecord,
    TeamRecord,
    TeamSeasonRecord,
    TeamStandingRecord,
    TeamSummary,
)


class NbaRepository:
    UPSERT_BATCH_SIZE = 500

    def __init__(self, database: Database):
        self._sessions = database.session_factory

    def ensure_season(self, season_id: str) -> None:
        start_year = int(season_id[:4])
        self._upsert(
            Season,
            [
                SeasonRecord(
                    id=season_id,
                    start_year=start_year,
                    end_year=start_year + 1,
                )
            ],
        )

    def upsert_teams(self, records: Sequence[TeamRecord]) -> int:
        return self._upsert(Team, records)

    def upsert_players(self, records: Sequence[PlayerRecord]) -> int:
        return self._upsert(Player, records)

    def upsert_roster(
        self,
        season_id: str,
        team_id: int,
        entries: Sequence[RosterEntryRecord],
    ) -> int:
        if not entries:
            return 0

        players = [entry.player for entry in entries]
        rosters = [entry.roster for entry in entries]
        with self._sessions.begin() as session:
            self._execute_upsert(
                session,
                TeamSeason,
                [TeamSeasonRecord(team_id=team_id, season_id=season_id)],
            )
            self._execute_upsert(session, Player, players)
            self._execute_upsert(session, PlayerRoster, rosters)
        return len(entries)

    def upsert_games(self, records: Sequence[GameRecord]) -> int:
        return self._upsert(Game, records)

    def upsert_team_game_stats(
        self, records: Sequence[TeamGameStatsRecord]
    ) -> int:
        return self._upsert(TeamGameStats, records)

    def upsert_player_game_stats(
        self, records: Sequence[PlayerGameStatsRecord]
    ) -> int:
        return self._upsert(PlayerGameStats, records)

    def refresh_player_season_stats(self, season_id: str) -> int:
        with self._sessions() as session:
            result = session.execute(
                select(
                    PlayerGameStats.player_id.label("player_id"),
                    Game.season_id.label("season_id"),
                    func.count().label("games_played"),
                    func.avg(PlayerGameStats.minutes).label("minutes_per_game"),
                    func.avg(PlayerGameStats.points).label("points_per_game"),
                    func.avg(PlayerGameStats.rebounds).label("rebounds_per_game"),
                    func.avg(PlayerGameStats.assists).label("assists_per_game"),
                    func.avg(PlayerGameStats.three_pointers_made).label(
                        "three_pointers_per_game"
                    ),
                    func.avg(PlayerGameStats.steals).label("steals_per_game"),
                    func.avg(PlayerGameStats.blocks).label("blocks_per_game"),
                    func.avg(PlayerGameStats.turnovers).label("turnovers_per_game"),
                    (
                        func.sum(PlayerGameStats.field_goals_made)
                        / func.nullif(
                            func.sum(PlayerGameStats.field_goals_attempted), 0
                        )
                    ).label("field_goal_percentage"),
                    (
                        func.sum(PlayerGameStats.three_pointers_made)
                        / func.nullif(
                            func.sum(PlayerGameStats.three_pointers_attempted), 0
                        )
                    ).label("three_point_percentage"),
                    (
                        func.sum(PlayerGameStats.free_throws_made)
                        / func.nullif(
                            func.sum(PlayerGameStats.free_throws_attempted), 0
                        )
                    ).label("free_throw_percentage"),
                )
                .join(Game, Game.id == PlayerGameStats.game_id)
                .where(
                    Game.season_id == season_id,
                    PlayerGameStats.played.is_(True),
                )
                .group_by(PlayerGameStats.player_id, Game.season_id)
            )
            records = [
                PlayerSeasonStatsRecord.model_validate(row._mapping)
                for row in result
            ]
        return self._upsert(PlayerSeasonStats, records)

    def upsert_standings(self, records: Sequence[TeamStandingRecord]) -> int:
        if not records:
            return 0

        team_seasons = [
            TeamSeasonRecord(
                team_id=record.team_id,
                season_id=record.season_id,
                conference=record.conference,
                division=record.division,
            )
            for record in records
        ]
        with self._sessions.begin() as session:
            self._execute_upsert(session, TeamSeason, team_seasons)
            return self._execute_upsert(session, TeamStanding, records)

    def get_team_ids(self) -> list[int]:
        with self._sessions() as session:
            return list(
                session.scalars(
                    select(Team.id).where(Team.is_nba.is_(True)).order_by(Team.id)
                )
            )

    def get_all_team_ids(self) -> list[int]:
        with self._sessions() as session:
            return list(session.scalars(select(Team.id).order_by(Team.id)))

    def has_games(self, season_id: str) -> bool:
        with self._sessions() as session:
            count = session.scalar(
                select(func.count())
                .select_from(Game)
                .where(Game.season_id == season_id)
            )
            return count is not None and count > 0

    def list_teams(self) -> list[TeamSummary]:
        with self._sessions() as session:
            rows = session.execute(
                select(
                    Team.id,
                    Team.full_name,
                    Team.abbreviation,
                    Team.city,
                )
                .where(Team.is_nba.is_(True))
                .order_by(Team.abbreviation)
            )
            return [TeamSummary.model_validate(row._mapping) for row in rows]

    def list_players(
        self, team_id: int | None, season_id: str | None
    ) -> list[PlayerSummary]:
        query = (
            select(
                Player.id.label("id"),
                Player.full_name,
                PlayerRoster.team_id,
                Team.abbreviation,
                PlayerRoster.season_id,
                PlayerRoster.position,
                PlayerRoster.jersey_number,
            )
            .outerjoin(PlayerRoster, PlayerRoster.player_id == Player.id)
            .outerjoin(Team, Team.id == PlayerRoster.team_id)
            .order_by(Player.full_name)
        )
        if team_id is not None:
            query = query.where(PlayerRoster.team_id == team_id)
        if season_id is not None:
            query = query.where(PlayerRoster.season_id == season_id)
        with self._sessions() as session:
            return [
                PlayerSummary.model_validate(row._mapping)
                for row in session.execute(query)
            ]

    def list_standings(self, season_id: str) -> list[StandingSummary]:
        query = (
            select(
                Team.abbreviation,
                TeamStanding.conference,
                TeamStanding.division,
                TeamStanding.wins,
                TeamStanding.losses,
                TeamStanding.win_percentage,
                TeamStanding.conference_rank,
                TeamStanding.division_rank,
            )
            .join(Team, Team.id == TeamStanding.team_id)
            .where(
                TeamStanding.season_id == season_id,
                TeamStanding.season_type == SeasonType.REGULAR.value,
            )
            .order_by(TeamStanding.conference, TeamStanding.conference_rank)
        )
        with self._sessions() as session:
            return [
                StandingSummary.model_validate(row._mapping)
                for row in session.execute(query)
            ]

    def list_games(self, season_id: str) -> list[GameSummary]:
        query = (
            select(
                Game.id,
                Game.game_date,
                Game.game_type,
                Game.game_datetime_utc,
                Game.home_team_id,
                Game.away_team_id,
                Game.status_text,
                Game.home_score,
                Game.away_score,
            )
            .where(Game.season_id == season_id)
            .order_by(Game.game_date, Game.id)
        )
        with self._sessions() as session:
            return [
                GameSummary.model_validate(row._mapping)
                for row in session.execute(query)
            ]

    def list_player_season_stats(
        self, season_id: str
    ) -> list[PlayerSeasonStatsSummary]:
        query = (
            select(
                Player.id.label("id"),
                Player.full_name,
                PlayerSeasonStats.games_played,
                PlayerSeasonStats.minutes_per_game,
                PlayerSeasonStats.points_per_game,
                PlayerSeasonStats.rebounds_per_game,
                PlayerSeasonStats.assists_per_game,
                PlayerSeasonStats.three_pointers_per_game,
                PlayerSeasonStats.steals_per_game,
                PlayerSeasonStats.blocks_per_game,
                PlayerSeasonStats.turnovers_per_game,
                PlayerSeasonStats.field_goal_percentage,
                PlayerSeasonStats.three_point_percentage,
                PlayerSeasonStats.free_throw_percentage,
            )
            .join(Player, Player.id == PlayerSeasonStats.player_id)
            .where(PlayerSeasonStats.season_id == season_id)
            .order_by(PlayerSeasonStats.points_per_game.desc())
        )
        with self._sessions() as session:
            return [
                PlayerSeasonStatsSummary.model_validate(row._mapping)
                for row in session.execute(query)
            ]

    def _upsert(
        self,
        model: type[Base],
        records: Sequence[DomainRecord],
    ) -> int:
        if not records:
            return 0
        written = 0
        for offset in range(0, len(records), self.UPSERT_BATCH_SIZE):
            batch = records[offset : offset + self.UPSERT_BATCH_SIZE]
            with self._sessions.begin() as session:
                written += self._execute_upsert(session, model, batch)
        return written

    @staticmethod
    def _execute_upsert(
        session: Session,
        model: type[Base],
        records: Sequence[DomainRecord],
    ) -> int:
        if not records:
            return 0

        # SQLAlchemy's PostgreSQL bulk insert API requires mappings at this boundary.
        values = [record.model_dump(mode="python") for record in records]
        statement = insert(model).values(values)
        primary_key_columns = list(model.__table__.primary_key)
        primary_key_names = {column.name for column in primary_key_columns}
        update_fields = {
            key: getattr(statement.excluded, key)
            for key in values[0]
            if key not in primary_key_names
        }
        if any(column.name == "updated_at" for column in model.__table__.columns):
            update_fields["updated_at"] = func.now()
        if update_fields:
            statement = statement.on_conflict_do_update(
                index_elements=primary_key_columns,
                set_=update_fields,
            )
        else:
            statement = statement.on_conflict_do_nothing(
                index_elements=primary_key_columns
            )
        session.execute(statement)
        return len(records)
