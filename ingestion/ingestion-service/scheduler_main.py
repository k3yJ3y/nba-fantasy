import logging
import sys

from scheduler_service import SchedulerService
from services.nba_service import NbaService

logger = logging.getLogger(__name__)

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_INTERRUPTED = 130


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    service: NbaService | None = None
    try:
        service = NbaService()
        SchedulerService(service).run_forever()
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return EXIT_INTERRUPTED
    except Exception as exc:
        logger.exception("Scheduler failed")
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    finally:
        if service is not None:
            service.close()
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
