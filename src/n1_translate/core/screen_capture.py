"""Screen capture functionality using mss for fast, cross-platform screen capture."""

import time
from dataclasses import dataclass
from typing import Optional

import mss
import mss.tools
from PIL import Image


@dataclass
class Region:
    """Represents a screen region to capture."""

    x: int
    y: int
    width: int
    height: int
    monitor: int = 0  # 0 = all monitors combined

    def to_mss_monitor(self) -> dict:
        """Convert to mss monitor format."""
        return {
            "left": self.x,
            "top": self.y,
            "width": self.width,
            "height": self.height,
            "mon": self.monitor,
        }

    def is_valid(self) -> bool:
        """Check if region has valid dimensions."""
        return self.width > 0 and self.height > 0


class ScreenCapture:
    """High-performance screen capture using mss."""

    def __init__(self):
        self._sct: Optional[mss.mss] = None
        self._last_capture_time: float = 0
        self._last_image: Optional[Image.Image] = None

    def __enter__(self):
        self._sct = mss.mss()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._sct:
            self._sct.close()
            self._sct = None

    def _ensure_context(self):
        """Ensure mss context is available."""
        if self._sct is None:
            self._sct = mss.mss()

    def get_monitors(self) -> list[dict]:
        """Get list of available monitors."""
        self._ensure_context()
        return list(self._sct.monitors)

    def capture_region(self, region: Region) -> Optional[Image.Image]:
        """Capture a specific screen region.

        Args:
            region: The region to capture

        Returns:
            PIL Image of the captured region, or None if capture failed
        """
        if not region.is_valid():
            return None

        self._ensure_context()

        try:
            monitor = region.to_mss_monitor()
            sct_img = self._sct.grab(monitor)

            # Convert to PIL Image (RGB)
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")

            self._last_capture_time = time.time()
            self._last_image = img

            return img

        except Exception as e:
            print(f"Screen capture error: {e}")
            return None

    def capture_full_screen(self, monitor_index: int = 0) -> Optional[Image.Image]:
        """Capture full screen or specific monitor.

        Args:
            monitor_index: Monitor index (0 = all monitors, 1+ = specific monitor)

        Returns:
            PIL Image of the captured screen
        """
        self._ensure_context()

        try:
            monitors = self._sct.monitors
            if monitor_index >= len(monitors):
                monitor_index = 0

            sct_img = self._sct.grab(monitors[monitor_index])
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")

            return img

        except Exception as e:
            print(f"Full screen capture error: {e}")
            return None

    def get_last_capture_time(self) -> float:
        """Get timestamp of last capture."""
        return self._last_capture_time

    def get_last_image(self) -> Optional[Image.Image]:
        """Get the last captured image."""
        return self._last_image


# Singleton instance for convenience
_capture_instance: Optional[ScreenCapture] = None


def get_screen_capture() -> ScreenCapture:
    """Get or create the global screen capture instance."""
    global _capture_instance
    if _capture_instance is None:
        _capture_instance = ScreenCapture()
    return _capture_instance
