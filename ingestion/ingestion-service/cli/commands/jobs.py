import argparse

from cli.output import print_rows
from domain.enums import IngestionJobId, JobAdminCommand
from scheduler_service import SchedulerService
from services.nba_service import NbaService


def run(args: argparse.Namespace, service: NbaService) -> None:
    schedules = SchedulerService(service)
    jobs_command = JobAdminCommand(args.jobs_command)
    if jobs_command is JobAdminCommand.LIST:
        print_rows(schedules.list_schedules())
    elif jobs_command is JobAdminCommand.SET:
        schedules.set_schedule(IngestionJobId(args.job_id), args.cron, args.timezone)
    else:
        schedules.set_enabled(
            IngestionJobId(args.job_id),
            jobs_command is JobAdminCommand.ENABLE,
        )
