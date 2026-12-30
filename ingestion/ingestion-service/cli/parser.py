import argparse

from domain.enums import IngestionJobId, QueryCommand, SyncCommand
from services.season_calendar import SeasonCalendar
from settings import Settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="NBA fantasy data ingestion")
    commands = parser.add_subparsers(dest="command", required=True)

    # DB command
    db_parser = commands.add_parser("db", help="Manage the PostgreSQL schema")
    db_subparsers = db_parser.add_subparsers(dest="db_command", required=True)
    db_subparsers.add_parser("upgrade", help="Apply Alembic migrations")

    # Setup command
    setup_parser = commands.add_parser(
        "setup", help="Initial sync for current and previous seasons"
    )
    setup_parser.add_argument(
        "--seasons",
        nargs="+",
        help="Seasons to load, e.g. 2025-26 2026-27 (default: current and previous)",
    )

    # Sync command
    sync_parser = commands.add_parser("sync", help="Run one ingestion job once")
    sync_subparsers = sync_parser.add_subparsers(dest="sync_command", required=True)
    
    # TEAMS - no season argument
    teams_parser = sync_subparsers.add_parser(SyncCommand.TEAMS.value, help="Sync team identities")
    teams_parser.set_defaults(season=None)
    
    # SEASON - has season argument
    season_parser = sync_subparsers.add_parser(
        SyncCommand.SEASON.value, help="Sync a specific season"
    )
    season_parser.add_argument("--season", default=SeasonCalendar.current_season())
    
    # Other sync commands (rosters, schedule, box-scores, standings) - have season argument
    for sync_command in SyncCommand:
        if sync_command in (SyncCommand.TEAMS, SyncCommand.SEASON):
            continue
        command_parser = sync_subparsers.add_parser(sync_command.value)
        command_parser.add_argument("--season", default=SeasonCalendar.current_season())

    # Query command
    query_parser = commands.add_parser("query", help="Read stored data")
    query_subparsers = query_parser.add_subparsers(dest="query_command", required=True)
    
    query_subparsers.add_parser(QueryCommand.TEAMS.value)
    
    players_parser = query_subparsers.add_parser(QueryCommand.PLAYERS.value, help="List players")
    players_parser.add_argument("--team-id", type=int)
    players_parser.add_argument("--season")
    
    for query_command in (QueryCommand.STANDINGS, QueryCommand.GAMES, QueryCommand.PLAYER_STATS):
        command_parser = query_subparsers.add_parser(query_command.value)
        command_parser.add_argument(
            "--season",
            default=SeasonCalendar.current_season(),
        )
    
    query_subparsers.add_parser(QueryCommand.RUNS.value, help="List recent ingestion runs")

    # Scheduler command
    scheduler_parser = commands.add_parser("scheduler", help="Run the cron scheduler")
    scheduler_subparsers = scheduler_parser.add_subparsers(dest="scheduler_command", required=True)
    scheduler_subparsers.add_parser("start", help="Start the scheduler process")

    # Jobs command
    jobs_parser = commands.add_parser("jobs", help="Inspect or configure cron jobs")
    jobs_subparsers = jobs_parser.add_subparsers(dest="jobs_command", required=True)
    
    jobs_subparsers.add_parser("list", help="List all scheduled jobs")
    
    set_parser = jobs_subparsers.add_parser("set", help="Set schedule for a job")
    set_parser.add_argument(
        "job_id",
        choices=[job_id.value for job_id in IngestionJobId],
    )
    set_parser.add_argument("--cron", required=True, help="Five-field cron expression")
    set_parser.add_argument(
        "--timezone",
        default=Settings.from_environment().scheduler_default_timezone,
    )
    
    enable_parser = jobs_subparsers.add_parser("enable", help="Enable a scheduled job")
    enable_parser.add_argument(
        "job_id",
        choices=[job_id.value for job_id in IngestionJobId],
    )
    
    disable_parser = jobs_subparsers.add_parser("disable", help="Disable a scheduled job")
    disable_parser.add_argument(
        "job_id",
        choices=[job_id.value for job_id in IngestionJobId],
    )

    return parser
