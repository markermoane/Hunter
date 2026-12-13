"""Простая настройка логирования."""

import logging


def setup_logging() -> None:
    """Включает INFO-логирование корневого логгера."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
