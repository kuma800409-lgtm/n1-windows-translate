"""Screen capture functionality using mss for fast, cross-platform screen capture."""

import time
from dataclasses import dataclass
from typing import Optional

import mss
import mss.tools
from PIL import Image

from n1_translate.utils.logger import get_logger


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
        self._last_error: Optional[str] = None
        self._logger = get_logger()
        self._capture_count = 0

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
            self._logger.capture_debug("Created new mss context")

    def get_monitors(self) -> list[dict]:
        """Get list of available monitors."""
        self._ensure_context()
        monitors = list(self._sct.monitors)
        self._logger.capture_debug(f"Found {len(monitors)} monitors: {monitors}")
        return monitors

    def get_last_error(self) -> Optional[str]:
        """Get the last error message."""
        return self._last_error

    def capture_region(self, region: Region) -> Optional[Image.Image]:
        """Capture a specific screen region.

        Args:
            region: The region to capture

        Returns:
            PIL Image of the captured region, or None if capture failed
        """
        self._last_error = None

        if not region.is_valid():
            self._last_error = f"Invalid region dimensions: {region.width}x{region.height}"
            self._logger.warning(self._last_error)
            return None

        self._ensure_context()

        try:
            monitor = region.to_mss_monitor()
            self._logger.capture_debug(
                f"Capturing region: x={region.x}, y={region.y}, "
                f"w={region.width}, h={region.height}"
            )

            sct_img = self._sct.grab(monitor)

            # Convert to PIL Image (RGB)
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")

            self._last_capture_time = time.time()
            self._last_image = img
            self._capture_count += 1

            # Log every 10th capture to avoid spam
            if self._capture_count % 10 == 1:
                self._logger.capture_debug(
                    f"Capture #{self._capture_count}: {img.size[0]}x{img.size[1]} pixels"
                )

            # Check if image is mostly black (potential capture issue)
            if self._is_image_blank(img):
                self._last_error = "Captured image appears blank (all black or very dark)"
                self._logger.warning(self._last_error)

            return img

        except mss.exception.ScreenShotError as e:
            self._last_error = f"Screen capture failed: {e}"
            self._logger.error(self._last_error)
            return None
        except Exception as e:
            self._last_error = f"Screen capture error: {type(e).__name__}: {e}"
            self._logger.error(self._last_error)
            return None

    def _is_image_blank(self, img: Image.Image, threshold: int = 10) -> bool:
        """Check if an image is mostly blank/black."""
        try:
            # Sample a few pixels to check if image is blank
            width, height = img.size
            sample_points = [
                (width // 4, height // 4),
                (width // 2, height // 2),
                (3 * width // 4, 3 * height // 4),
            ]
            total_brightness = 0
            for x, y in sample_points:
                pixel = img.getpixel((x, y))
                total_brightness += sum(pixel[:3]) / 3

            avg_brightness = total_brightness / len(sample_points)
            return avg_brightness < threshold
        except Exception:
            return False

    def capture_full_screen(self, monitor_index: int = 0) -> Optional[Image.Image]:
        """Capture full screen or specific monitor.

        Args:
            monitor_index: Monitor index (0 = all monitors, 1+ = specific monitor)

        Returns:
            PIL Image of the captured screen
        """
        self._last_error = None
        self._ensure_context()

        try:
            monitors = self._sct.monitors
            if monitor_index >= len(monitors):
                self._logger.warning(
                    f"Monitor index {monitor_index} out of range, using 0"
                )
                monitor_index = 0

            sct_img = self._sct.grab(monitors[monitor_index])
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")

            self._logger.capture_debug(
                f"Full screen capture: monitor {monitor_index}, {img.size[0]}x{img.size[1]}"
            )

            return img

        except Exception as e:
            self._last_error = f"Full screen capture error: {type(e).__name__}: {e}"
            self._logger.error(self._last_error)
            return None

    def get_last_capture_time(self) -> float:
        """Get timestamp of last capture."""
        return self._last_capture_time

    def get_last_image(self) -> Optional[Image.Image]:
        """Get the last captured image."""
        return self._last_image

    def get_capture_count(self) -> int:
        """Get total number of captures performed."""
        return self._capture_count


# Singleton instance for convenience
_capture_instance: Optional[ScreenCapture] = None


def get_screen_capture() -> ScreenCapture:
    """Get or create the global screen capture instance."""
    global _capture_instance
    if _capture_instance is None:
        _capture_instance = ScreenCapture()
    return _capture_instance
