import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass

from database.ingestion_run_repository import IngestionRunRepository
from domain.enums import IngestionJobId
from domain.records import JobParameters

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class JobResult:
    rows_read: int = 0
    rows_written: int = 0


class IngestionJob(ABC):
    def __init__(
        self,
        job_id: IngestionJobId,
        run_repository: IngestionRunRepository,
    ):
        self.job_id = job_id
        self._run_repository = run_repository

    def execute(self, parameters: JobParameters | None = None) -> JobResult:
        run_parameters = parameters or JobParameters()
        run_id = self._run_repository.start(self.job_id, run_parameters)
        try:
            result = self.perform(run_parameters)
            self._run_repository.finish(
                run_id,
                rows_read=result.rows_read,
                rows_written=result.rows_written,
            )
            logger.info(
                "Job %s completed: read=%s written=%s",
                self.job_id,
                result.rows_read,
                result.rows_written,
            )
            return result
        except Exception as exc:
            try:
                self._run_repository.fail(run_id, str(exc))
            except Exception:
                logger.exception("Could not persist failed run %s", run_id)
            logger.exception("Job %s failed", self.job_id)
            raise

    @abstractmethod
    def perform(self, parameters: JobParameters) -> JobResult:
        raise NotImplementedError
