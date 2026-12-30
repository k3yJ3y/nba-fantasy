import argparse
from collections.abc import Callable

from cli.commands import jobs, query, scheduler, setup, sync
from services.nba_service import NbaService

CommandHandler = Callable[[argparse.Namespace, NbaService], None]

_HANDLERS: dict[str, CommandHandler] = {
    "setup": setup.run,
    "sync": sync.run,
    "query": query.run,
    "jobs": jobs.run,
    "scheduler": scheduler.run,
}


class CliApplication:
    def __init__(self, service: NbaService):
        self._service = service

    def run(self, args: argparse.Namespace) -> None:
        handler = _HANDLERS.get(args.command)
        if handler is None:
            raise ValueError(f"Unsupported command: {args.command}")
        handler(args, self._service)
