from enum import IntEnum, StrEnum


class SeasonType(StrEnum):
    REGULAR = "Regular Season"


class GameType(StrEnum):
    PRESEASON = "Preseason"
    REGULAR_SEASON = "Regular Season"
    ALL_STAR = "All-Star"
    PLAYOFFS = "Playoffs"
    PLAY_IN = "Play-In"
    OTHER = "Other"

    @classmethod
    def from_game_id(cls, game_id: str) -> "GameType":
        return {
            "001": cls.PRESEASON,
            "002": cls.REGULAR_SEASON,
            "003": cls.ALL_STAR,
            "004": cls.PLAYOFFS,
            "005": cls.PLAY_IN,
        }.get(game_id[:3], cls.OTHER)


class GameStatus(IntEnum):
    SCHEDULED = 1
    IN_PROGRESS = 2
    FINAL = 3


class IngestionJobId(StrEnum):
    SYNC_TEAMS = "sync-teams"
    SYNC_ROSTERS = "sync-rosters"
    SYNC_SCHEDULE = "sync-schedule"
    SYNC_BOX_SCORES = "sync-box-scores"
    SYNC_STANDINGS = "sync-standings"


class JobRunStatus(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class SyncCommand(StrEnum):
    TEAMS = "teams"
    ROSTERS = "rosters"
    SCHEDULE = "schedule"
    BOX_SCORES = "box-scores"
    STANDINGS = "standings"
    SEASON = "season"

    @property
    def job_id(self) -> IngestionJobId | None:
        return {
            SyncCommand.TEAMS: IngestionJobId.SYNC_TEAMS,
            SyncCommand.ROSTERS: IngestionJobId.SYNC_ROSTERS,
            SyncCommand.SCHEDULE: IngestionJobId.SYNC_SCHEDULE,
            SyncCommand.BOX_SCORES: IngestionJobId.SYNC_BOX_SCORES,
            SyncCommand.STANDINGS: IngestionJobId.SYNC_STANDINGS,
            SyncCommand.SEASON: None,
        }[self]


class QueryCommand(StrEnum):
    TEAMS = "teams"
    PLAYERS = "players"
    STANDINGS = "standings"
    GAMES = "games"
    PLAYER_STATS = "player-stats"
    RUNS = "runs"


class JobAdminCommand(StrEnum):
    LIST = "list"
    SET = "set"
    ENABLE = "enable"
    DISABLE = "disable"
