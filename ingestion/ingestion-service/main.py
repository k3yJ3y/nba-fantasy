import logging
import sys
from zoneinfo import ZoneInfoNotFoundError

from cli.application import CliApplication
from cli.commands import db
from cli.parser import build_parser
from services.nba_service import NbaService

logger = logging.getLogger(__name__)

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE_ERROR = 2
EXIT_INTERRUPTED = 130


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    command_name = "cli"
    try:
        parser = build_parser()
        args = parser.parse_args()
        command_name = args.command

        if args.command == "db":
            db.run(args)
            return EXIT_OK

        service = NbaService()
        try:
            CliApplication(service).run(args)
        finally:
            service.close()
    except (ValueError, ZoneInfoNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_USAGE_ERROR
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return EXIT_INTERRUPTED
    except Exception as exc:
        logger.exception("Command '%s' failed", command_name)
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
