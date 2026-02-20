"""Logging setup using loguru with stdlib interception."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from loguru import logger

from src.config.models import LoggingSettings


class _InterceptHandler(logging.Handler):
    """Route stdlib logging to loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


def setup_logging(settings: LoggingSettings, logs_dir: str = "logs") -> None:
    """Configure loguru: stderr + rotating file, intercept stdlib logging."""
    logger.remove()

    logger.add(
        sys.stderr,
        level=settings.level,
        format=settings.format,
    )

    log_path = Path(logs_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    logger.add(
        str(log_path / "fvg_bot.log"),
        level=settings.level,
        format=settings.format,
        rotation=settings.rotation,
        retention=settings.retention,
    )

    logging.basicConfig(handlers=[_InterceptHandler()], level=0, force=True)
