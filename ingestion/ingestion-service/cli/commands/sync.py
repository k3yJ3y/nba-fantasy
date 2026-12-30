import argparse

from domain.enums import SyncCommand
from domain.records import JobParameters
from services.nba_service import NbaService
from services.season_calendar import SeasonCalendar


def run(args: argparse.Namespace, service: NbaService) -> None:
    sync_command = SyncCommand(args.sync_command)
    season_id: str | None = args.season
    if sync_command is SyncCommand.SEASON:
        service.sync_season(season_id or SeasonCalendar.current_season())
        return
    job_id = sync_command.job_id
    if job_id is None:
        raise ValueError(f"No ingestion job is registered for {sync_command.value}")
    parameters = (
        JobParameters(season_id=season_id)
        if season_id is not None
        else JobParameters()
    )
    service.jobs[job_id].execute(parameters)
