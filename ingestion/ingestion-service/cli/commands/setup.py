import argparse

from services.data_mapping import season_years
from services.nba_service import NbaService
from services.season_calendar import SeasonCalendar


def run(args: argparse.Namespace, service: NbaService) -> None:
    seasons: list[str] = args.seasons or SeasonCalendar.recent_seasons(2)
    for season in seasons:
        season_years(season)
    service.setup(seasons)
