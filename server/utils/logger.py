import logging
import os

def get_logger(name: str) -> logging.Logger:
    """
    Configure and return a centralized application logger.

    Args:
        name: Name of the module requesting the logger.

    Returns:
        Configured Python logger.
    """

    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    numeric_level = getattr(logging, log_level, logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    return logging.getLogger(name)
