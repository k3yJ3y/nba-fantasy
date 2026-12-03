import logging
import threading
import time
from collections.abc import Callable
from typing import Protocol, TypeVar, cast

import numpy as np
import pandas as pd
from pydantic import BaseModel
from nba_api.stats.endpoints import (
    commonteamroster,
    leaguestandingsv3,
    playergamelogs,
    scheduleleaguev2,
    teamgamelogs,
)
from nba_api.stats.static import teams
from requests.exceptions import SSLError

from domain.enums import SeasonType
from clients.nba_stats_dto import (
    PlayerGameLogDto,
    ScheduleGameDto,
    StandingDto,
    TeamGameLogDto,
)
from clients.roster_player_dto import RosterPlayerDto
from clients.team_dto import TeamDto

logger = logging.getLogger(__name__)
T = TypeVar("T")
DtoT = TypeVar("DtoT", bound=BaseModel)


class DatasetResult(Protocol):
    def get_data_frame(self) -> pd.DataFrame: ...


class NbaStatsClient:
    def __init__(
        self,
        request_interval_seconds: float = 0.8,
        timeout_seconds: int = 30,
        max_attempts: int = 3,
    ):
        self._request_interval_seconds = request_interval_seconds
        self._timeout_seconds = timeout_seconds
        self._max_attempts = max_attempts
        self._request_lock = threading.Lock()
        self._last_request_started = 0.0

    def get_teams(self) -> list[TeamDto]:
        return [TeamDto.model_validate(team) for team in teams.get_teams()]

    def get_roster(self, team_id: int, season: str) -> list[RosterPlayerDto]:
        endpoint = self._request(
            lambda: commonteamroster.CommonTeamRoster(
                team_id=team_id, season=season, timeout=self._timeout_seconds
            )
        )
        return self._rows(RosterPlayerDto, endpoint.common_team_roster)

    def get_schedule(self, season: str) -> list[ScheduleGameDto]:
        endpoint = self._request(
            lambda: scheduleleaguev2.ScheduleLeagueV2(
                season=season, timeout=self._timeout_seconds
            )
        )
        return self._rows(ScheduleGameDto, endpoint.season_games)

    def get_player_game_logs(self, season: str) -> list[PlayerGameLogDto]:
        endpoint = self._request(
            lambda: playergamelogs.PlayerGameLogs(
                season_nullable=season,
                season_type_nullable=SeasonType.REGULAR.value,
                timeout=self._timeout_seconds,
            )
        )
        return self._rows(PlayerGameLogDto, endpoint.player_game_logs)

    def get_team_game_logs(self, season: str) -> list[TeamGameLogDto]:
        endpoint = self._request(
            lambda: teamgamelogs.TeamGameLogs(
                season_nullable=season,
                season_type_nullable=SeasonType.REGULAR.value,
                timeout=self._timeout_seconds,
            )
        )
        return self._rows(TeamGameLogDto, endpoint.team_game_logs)

    def get_standings(self, season: str) -> list[StandingDto]:
        endpoint = self._request(
            lambda: leaguestandingsv3.LeagueStandingsV3(
                season=season,
                season_type=SeasonType.REGULAR.value,
                timeout=self._timeout_seconds,
            )
        )
        return self._rows(StandingDto, endpoint.standings)

    def _request(self, request: Callable[[], T]) -> T:
        last_error: Exception | None = None
        for attempt in range(1, self._max_attempts + 1):
            with self._request_lock:
                delay = self._request_interval_seconds - (
                    time.monotonic() - self._last_request_started
                )
                if delay > 0:
                    time.sleep(delay)
                self._last_request_started = time.monotonic()
            try:
                return request()
            except SSLError:
                raise
            except Exception as exc:
                last_error = exc
                if attempt == self._max_attempts:
                    raise
                delay = min(2**attempt, 10)
                logger.warning(
                    "NBA Stats request failed (attempt %s/%s); retrying in %s seconds: %s",
                    attempt,
                    self._max_attempts,
                    delay,
                    exc,
                )
                time.sleep(delay)
        raise RuntimeError("NBA Stats request failed without an exception") from last_error

    @staticmethod
    def _rows(dto_type: type[DtoT], dataset: DatasetResult) -> list[DtoT]:
        dataframe = dataset.get_data_frame()
        if dataframe.empty:
            return []

        raw_rows = cast(list[dict[str, object]], dataframe.to_dict(orient="records"))
        parsed: list[DtoT] = []
        for raw_row in raw_rows:
            row: dict[str, object | None] = {}
            for key, value in raw_row.items():
                if pd.isna(value):
                    row[key] = None
                elif isinstance(value, np.generic):
                    row[key] = value.item()
                else:
                    row[key] = value
            parsed.append(dto_type.model_validate(row))
        return parsed
