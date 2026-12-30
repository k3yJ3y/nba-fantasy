import json
from collections.abc import Sequence

from domain.records import DomainRecord


def print_rows(rows: Sequence[DomainRecord]) -> None:
    """Print typed records as JSON to stdout."""
    print(json.dumps([row.model_dump(mode="json") for row in rows], indent=2))
