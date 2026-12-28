"""Rotating file and console logging setup with secret redaction for Zodmate."""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path


class SecretRedactingFilter(logging.Filter):
    """Prevents accidental logging of Telegram bot tokens or API keys."""

    TOKEN_PATTERN = re.compile(r"\b\d{8,12}:[A-Za-z0-9_-]{30,50}\b")
    AI_KEY_PATTERN = re.compile(r"\bAIza[0-9A-Za-z_-]{25,45}\b")

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self.TOKEN_PATTERN.sub("[REDACTED_TG_TOKEN]", record.msg)
            record.msg = self.AI_KEY_PATTERN.sub("[REDACTED_API_KEY]", record.msg)
        if record.args:
            redacted_args = []
            for arg in record.args if isinstance(record.args, tuple) else (record.args,):
                if isinstance(arg, str):
                    arg = self.TOKEN_PATTERN.sub("[REDACTED_TG_TOKEN]", arg)
                    arg = self.AI_KEY_PATTERN.sub("[REDACTED_API_KEY]", arg)
                redacted_args.append(arg)
            record.args = tuple(redacted_args)
        return True


def setup_logging(log_level: str = "INFO", log_file: str = "logs/zodmate_bot.log") -> logging.Logger:
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    level = getattr(logging, log_level.upper(), logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()

    redactor = SecretRedactingFilter()

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(redactor)

    file_handler = RotatingFileHandler(
        log_path, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(redactor)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    return logging.getLogger("zodmate")
