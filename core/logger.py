import logging
import json
import os
import sys
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from context import get_request_id


class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "module": record.module,
            "line": record.lineno,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
        }

        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)

        for key, value in record.__dict__.items():
            if key not in logging.LogRecord(None, None, "", 0, "", None, None).__dict__:
                log_record[key] = value

        return json.dumps(log_record)


class ContextFilter(logging.Filter):
    def filter(self, record):
        record.request_id = get_request_id() or "-"
        return True


logger = logging.getLogger(__name__)
logger.setLevel(
    logging.INFO if os.environ.get("ENVIRONMENT", "") == "production" else logging.DEBUG
)

json_formatter = JSONFormatter()

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(json_formatter)

os.makedirs("logs", exist_ok=True)
file_handler = RotatingFileHandler(
    "logs/app.log", maxBytes=10 * 1024 * 1024, encoding="utf-8", backupCount=5
)
file_handler.setFormatter(json_formatter)

if not logger.handlers:
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

logger.addFilter(ContextFilter())
