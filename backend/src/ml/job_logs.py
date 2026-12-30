import logging
from collections import deque

MAX_JOB_LOG_LINES = 2000


class JobLogHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self._records: deque[str] = deque(maxlen=MAX_JOB_LOG_LINES)

    def emit(self, record: logging.LogRecord):
        self._records.append(self.format(record))

    def clear(self):
        self._records.clear()

    def get_text(self) -> str:
        return "\n".join(self._records.copy())


job_log_handler = JobLogHandler()


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
        handlers=[logging.StreamHandler(), job_log_handler],
    )
    # Logs every request with its full URL
    logging.getLogger("httpx2").setLevel(logging.WARNING)
