import argparse
import json
import logging
from collections.abc import Sequence
from pathlib import Path

from alembic import command
from alembic.config import Config

from domain.enums import IngestionJobId, JobAdminCommand, QueryCommand, SyncCommand
from domain.records import DomainRecord, JobParameters
from scheduler_service import SchedulerService
from services.nba_service import NbaService
from services.data_mapping import season_years
from services.season_calendar import SeasonCalendar
from settings import Settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="NBA fantasy data ingestion")
    commands = parser.add_subparsers(dest="command", required=True)

    db_parser = commands.add_parser("db", help="Manage the PostgreSQL schema")
    db_parser.add_subparsers(dest="db_command", required=True).add_parser(
        "upgrade", help="Apply Alembic migrations"
    )

    setup_parser = commands.add_parser(
        "setup", help="Initial sync for current and previous seasons"
    )
    setup_parser.add_argument(
        "--seasons",
        nargs="+",
        help="Seasons to load, e.g. 2025-26 2026-27 (default: current and previous)",
    )

    sync_parser = commands.add_parser("sync", help="Run one ingestion job once")
    sync_commands = sync_parser.add_subparsers(dest="sync_command", required=True)
    sync_commands.add_parser(
        SyncCommand.TEAMS.value, help="Sync team identities"
    ).set_defaults(season=None)
    for sync_command in SyncCommand:
        if sync_command in (SyncCommand.TEAMS, SyncCommand.SEASON):
            continue
        command_parser = sync_commands.add_parser(sync_command.value)
        command_parser.add_argument("--season", default=SeasonCalendar.current_season())
    season_parser = sync_commands.add_parser(SyncCommand.SEASON.value)
    season_parser.add_argument("--season", default=SeasonCalendar.current_season())

    query_parser = commands.add_parser("query", help="Read stored data")
    query_commands = query_parser.add_subparsers(dest="query_command", required=True)
    query_commands.add_parser(QueryCommand.TEAMS.value)
    players_parser = query_commands.add_parser(QueryCommand.PLAYERS.value)
    players_parser.add_argument("--team-id", type=int)
    players_parser.add_argument("--season")
    for query_command in (
        QueryCommand.STANDINGS,
        QueryCommand.GAMES,
        QueryCommand.PLAYER_STATS,
    ):
        command_parser = query_commands.add_parser(query_command.value)
        command_parser.add_argument(
            "--season",
            default=SeasonCalendar.current_season(),
        )
    query_commands.add_parser(QueryCommand.RUNS.value)

    scheduler_parser = commands.add_parser("scheduler", help="Run the cron scheduler")
    scheduler_parser.add_subparsers(dest="scheduler_command", required=True).add_parser(
        "start"
    )

    jobs_parser = commands.add_parser("jobs", help="Inspect or configure cron jobs")
    job_commands = jobs_parser.add_subparsers(dest="jobs_command", required=True)
    job_commands.add_parser("list")
    set_parser = job_commands.add_parser("set")
    set_parser.add_argument(
        "job_id",
        choices=[job_id.value for job_id in IngestionJobId],
    )
    set_parser.add_argument("--cron", required=True, help="Five-field cron expression")
    set_parser.add_argument(
        "--timezone",
        default=Settings.from_environment().scheduler_default_timezone,
    )
    for name in ("enable", "disable"):
        job_commands.add_parser(name).add_argument(
            "job_id",
            choices=[job_id.value for job_id in IngestionJobId],
        )

    return parser


def _upgrade_database() -> None:
    config = Config(str(Path(__file__).with_name("alembic.ini")))
    command.upgrade(config, "head")


def _print_rows(rows: Sequence[DomainRecord]) -> None:
    print(json.dumps([row.model_dump(mode="json") for row in rows], indent=2))


def _run_sync(
    nba_service: NbaService,
    sync_command: SyncCommand,
    season_id: str | None,
) -> None:
    if sync_command is SyncCommand.SEASON:
        nba_service.sync_season(season_id or SeasonCalendar.current_season())
        return
    job_id = sync_command.job_id
    if job_id is None:
        raise ValueError(f"No ingestion job is registered for {sync_command.value}")
    parameters = (
        JobParameters(season_id=season_id)
        if season_id is not None
        else JobParameters()
    )
    nba_service.jobs[job_id].execute(parameters)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "db":
        _upgrade_database()
        return

    nba_service = NbaService()
    try:
        if args.command == "setup":
            seasons = args.seasons or SeasonCalendar.recent_seasons(2)
            for season in seasons:
                season_years(season)
            nba_service.setup(seasons)
        elif args.command == "sync":
            sync_command = SyncCommand(args.sync_command)
            season_id = args.season
            _run_sync(nba_service, sync_command, season_id)
        elif args.command == "query":
            query_command = QueryCommand(args.query_command)
            rows: Sequence[DomainRecord]
            if query_command is QueryCommand.TEAMS:
                rows = nba_service.queries.teams()
            elif query_command is QueryCommand.PLAYERS:
                rows = nba_service.queries.players.list_players(
                    args.team_id, args.season
                )
            elif query_command is QueryCommand.STANDINGS:
                rows = nba_service.queries.standings(args.season)
            elif query_command is QueryCommand.GAMES:
                rows = nba_service.queries.games(args.season)
            elif query_command is QueryCommand.PLAYER_STATS:
                rows = nba_service.queries.players.list_season_stats(args.season)
            else:
                rows = nba_service.queries.recent_runs()
            _print_rows(rows)
        elif args.command == "jobs":
            schedules = SchedulerService(nba_service)
            jobs_command = JobAdminCommand(args.jobs_command)
            if jobs_command is JobAdminCommand.LIST:
                _print_rows(schedules.list_schedules())
            elif jobs_command is JobAdminCommand.SET:
                schedules.set_schedule(
                    IngestionJobId(args.job_id), args.cron, args.timezone
                )
            else:
                schedules.set_enabled(
                    IngestionJobId(args.job_id),
                    jobs_command is JobAdminCommand.ENABLE,
                )
        elif args.command == "scheduler":
            SchedulerService(nba_service).run_forever()
    finally:
        if args.command != "scheduler":
            nba_service.close()


if __name__ == "__main__":
    main()
