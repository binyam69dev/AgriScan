"""Logging setup: one console handler plus a rotating file handler.

Logs are written to ``<LOG_DIR>/agriscan.log`` so request traffic from the
ESP32-CAM can be inspected after a failed demonstration attempt.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask

LOG_FILENAME = "agriscan.log"
LOG_FORMAT = "%(asctime)s %(levelname)-8s [%(name)s] %(message)s"


def configure_logging(app: Flask) -> None:
    """Attach fresh handlers to the application logger.

    Handlers are cleared first so repeated ``create_app`` calls (as in tests)
    do not duplicate log lines or leak file handles between instances.
    """
    log_dir = Path(app.config["LOG_DIR"])
    log_dir.mkdir(parents=True, exist_ok=True)

    level = getattr(logging, str(app.config["LOG_LEVEL"]), logging.INFO)
    formatter = logging.Formatter(LOG_FORMAT)

    file_handler = RotatingFileHandler(
        log_dir / LOG_FILENAME,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)

    logger = app.logger
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    logger.setLevel(level)
    logger.propagate = False
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
