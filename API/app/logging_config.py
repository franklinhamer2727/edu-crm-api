# app/logging_config.py
from logging.config import dictConfig


def setup_logging(level: str = "DEBUG"):
    dictConfig({
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {"format": "%(asctime)s %(levelname)s [%(name)s] %(message)s"}
        },
        "handlers": {
            "console": {"class": "logging.StreamHandler", "formatter": "default"}
        },
        "loggers": {
            "uvicorn":        {"handlers": ["console"], "level": level, "propagate": False},
            "uvicorn.error":  {"handlers": ["console"], "level": level, "propagate": False},
            "uvicorn.access": {"handlers": ["console"], "level": level, "propagate": False},
            "app":            {"handlers": ["console"], "level": level, "propagate": False},
            "mail":           {"handlers": ["console"], "level": "DEBUG", "propagate": False},
        },
        "root": {"level": level, "handlers": ["console"]},
    })
