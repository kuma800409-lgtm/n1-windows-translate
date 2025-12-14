"""Logging utilities for N1 Windows Translate."""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from n1_translate.config import settings


class N1Logger:
    """Centralized logging for the application."""

    _instance: Optional["N1Logger"] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if N1Logger._initialized:
            return
        N1Logger._initialized = True

        self._logger = logging.getLogger("n1_translate")
        self._logger.setLevel(logging.DEBUG)

        self._ui_callback: Optional[Callable[[str, str], None]] = None
        self._debug_mode = False
        self._capture_save_path: Optional[Path] = None

        self._setup_file_handler()
        self._setup_console_handler()

    def _setup_file_handler(self):
        """Set up file logging."""
        log_dir = settings.config_dir / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        log_file = log_dir / f"n1_translate_{datetime.now().strftime('%Y%m%d')}.log"

        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        self._logger.addHandler(file_handler)
        self._log_file_path = log_file

    def _setup_console_handler(self):
        """Set up console logging."""
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(
            logging.Formatter("%(levelname)s: %(message)s")
        )
        self._logger.addHandler(console_handler)

    def set_ui_callback(self, callback: Callable[[str, str], None]):
        """Set callback for UI logging. Callback receives (level, message)."""
        self._ui_callback = callback

    def set_debug_mode(self, enabled: bool):
        """Enable or disable debug mode."""
        self._debug_mode = enabled
        if enabled:
            self._capture_save_path = settings.config_dir / "debug_captures"
            self._capture_save_path.mkdir(parents=True, exist_ok=True)
            self.info(f"Debug mode enabled. Captures saved to: {self._capture_save_path}")
        else:
            self._capture_save_path = None
            self.info("Debug mode disabled")

    def is_debug_mode(self) -> bool:
        """Check if debug mode is enabled."""
        return self._debug_mode

    def get_capture_save_path(self) -> Optional[Path]:
        """Get path for saving debug captures."""
        return self._capture_save_path

    def get_log_file_path(self) -> Path:
        """Get the current log file path."""
        return self._log_file_path

    def _log(self, level: int, message: str, notify_ui: bool = True):
        """Internal logging method."""
        self._logger.log(level, message)

        if notify_ui and self._ui_callback:
            level_name = logging.getLevelName(level)
            self._ui_callback(level_name, message)

    def debug(self, message: str, notify_ui: bool = False):
        """Log debug message."""
        self._log(logging.DEBUG, message, notify_ui)

    def info(self, message: str, notify_ui: bool = True):
        """Log info message."""
        self._log(logging.INFO, message, notify_ui)

    def warning(self, message: str, notify_ui: bool = True):
        """Log warning message."""
        self._log(logging.WARNING, message, notify_ui)

    def error(self, message: str, notify_ui: bool = True):
        """Log error message."""
        self._log(logging.ERROR, message, notify_ui)

    def critical(self, message: str, notify_ui: bool = True):
        """Log critical message."""
        self._log(logging.CRITICAL, message, notify_ui)

    def ocr_debug(self, message: str):
        """Log OCR-specific debug info."""
        self._log(logging.DEBUG, f"[OCR] {message}", notify_ui=False)

    def capture_debug(self, message: str):
        """Log capture-specific debug info."""
        self._log(logging.DEBUG, f"[CAPTURE] {message}", notify_ui=False)

    def translation_debug(self, message: str):
        """Log translation-specific debug info."""
        self._log(logging.DEBUG, f"[TRANS] {message}", notify_ui=False)


_logger: Optional[N1Logger] = None


def get_logger() -> N1Logger:
    """Get the global logger instance."""
    global _logger
    if _logger is None:
        _logger = N1Logger()
    return _logger
