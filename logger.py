"""
logger.py — Colored logging wrapper using Rich

Usage:
    from logger import get_logger

    log = get_logger("my_module")
    log.info("Starting scan...")
    log.success("Done!")
    log.warning("No response from host")
    log.error("Connection refused")
    log.debug("Raw packet: ...")
"""

from rich.console import Console
from rich.logging import RichHandler
from rich.theme import Theme
import logging

# Custom theme for consistent colors across all projects
_THEME = Theme({
    "info":    "cyan",
    "warning": "yellow",
    "error":   "bold red",
    "debug":   "dim white",
    "success": "bold green",
})

_console = Console(theme=_THEME)

# ── Custom SUCCESS level ───────────────────────────────────────────────────────
SUCCESS_LEVEL = 25
logging.addLevelName(SUCCESS_LEVEL, "SUCCESS")


def _success(self, message, *args, **kwargs):
    if self.isEnabledFor(SUCCESS_LEVEL):
        self._log(SUCCESS_LEVEL, message, args, **kwargs)


logging.Logger.success = _success  # type: ignore[attr-defined]


# ── Factory ────────────────────────────────────────────────────────────────────
def get_logger(name: str, level: str = "INFO") -> logging.Logger:
    """
    Return a Rich-powered logger for the given module name.

    Args:
        name:  Logger name (use __name__ or a short project label).
        level: Logging level string — DEBUG / INFO / WARNING / ERROR.

    Returns:
        logging.Logger with Rich handler attached.

    Example:
        log = get_logger(__name__, level="DEBUG")
        log.info("Ready")
        log.success("Target found")
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = RichHandler(
            console=_console,
            show_time=True,
            show_level=True,
            show_path=False,
            rich_tracebacks=True,
            markup=True,
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.propagate = False
    return logger


# ── Quick helpers (module-level shortcuts) ─────────────────────────────────────
_default = get_logger("utils")

info    = _default.info
warning = _default.warning
error   = _default.error
debug   = _default.debug
success = _default.success  # type: ignore[attr-defined]


# ── Demo ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    log = get_logger("demo", level="DEBUG")
    log.debug("Debug message — very verbose")
    log.info("Info message — normal operation")
    log.success("Success message — task completed")   # type: ignore[attr-defined]
    log.warning("Warning — something looks off")
    log.error("Error — something went wrong")
