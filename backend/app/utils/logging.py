"""Application logging configuration."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from app.config.settings import settings

_CONFIGURED = False


def setup_logging(log_dir: Optional[str] = "logs") -> None:
    """Configure root + aquasilure loggers once."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    level = logging.DEBUG if settings.app_debug else logging.INFO
    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(level)

    # Console
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    console.setLevel(level)
    root.addHandler(console)

    # Rotating file (optional directory)
    if log_dir:
        path = Path(log_dir)
        path.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            path / "aquasilure.log",
            maxBytes=5_000_000,
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setFormatter(fmt)
        file_handler.setLevel(level)
        root.addHandler(file_handler)

        security_handler = RotatingFileHandler(
            path / "security.log",
            maxBytes=2_000_000,
            backupCount=5,
            encoding="utf-8",
        )
        security_handler.setFormatter(fmt)
        logging.getLogger("aquasilure.security").addHandler(security_handler)
        logging.getLogger("aquasilure.security").setLevel(logging.INFO)

    # Quiet noisy libs
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.app_debug else logging.WARNING
    )

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced application logger."""
    return logging.getLogger(f"aquasilure.{name}")
