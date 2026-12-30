import argparse

from scheduler_service import SchedulerService
from services.nba_service import NbaService


def run(args: argparse.Namespace, service: NbaService) -> None:
    if args.scheduler_command != "start":
        raise ValueError(f"Unsupported scheduler command: {args.scheduler_command}")
    SchedulerService(service).run_forever()
