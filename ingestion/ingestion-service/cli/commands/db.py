import argparse
from pathlib import Path

from alembic import command
from alembic.config import Config

SERVICE_ROOT = Path(__file__).resolve().parents[2]


def upgrade_database() -> None:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    command.upgrade(config, "head")


def run(args: argparse.Namespace) -> None:
    if args.db_command != "upgrade":
        raise ValueError(f"Unsupported db command: {args.db_command}")
    upgrade_database()
