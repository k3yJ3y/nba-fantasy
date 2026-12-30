import argparse
from collections.abc import Sequence

from cli.output import print_rows
from domain.enums import QueryCommand
from domain.records import DomainRecord
from services.nba_service import NbaService


def run(args: argparse.Namespace, service: NbaService) -> None:
    query_command = QueryCommand(args.query_command)
    rows: Sequence[DomainRecord]
    if query_command is QueryCommand.TEAMS:
        rows = service.queries.teams()
    elif query_command is QueryCommand.PLAYERS:
        rows = service.queries.players.list_players(args.team_id, args.season)
    elif query_command is QueryCommand.STANDINGS:
        rows = service.queries.standings(args.season)
    elif query_command is QueryCommand.GAMES:
        rows = service.queries.games(args.season)
    elif query_command is QueryCommand.PLAYER_STATS:
        rows = service.queries.players.list_season_stats(args.season)
    else:
        rows = service.queries.recent_runs()
    print_rows(rows)
