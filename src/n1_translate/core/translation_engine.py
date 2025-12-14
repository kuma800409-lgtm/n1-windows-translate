"""Core translation engine that orchestrates OCR and translation."""

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

from n1_translate.config import settings
from n1_translate.core.ocr_engine import get_ocr_manager
from n1_translate.core.screen_capture import Region, get_screen_capture
from n1_translate.services.translation import get_translation_manager
from n1_translate.utils.logger import get_logger


@dataclass
class TranslationResult:
    """Result of a translation operation."""

    original_text: str
    translated_text: str
    source_language: str
    target_language: str
    ocr_time_ms: float
    translation_time_ms: float
    total_time_ms: float
    timestamp: float


class TranslationEngine:
    """Engine that performs continuous OCR and translation on a screen region."""

    def __init__(self):
        self._region: Optional[Region] = None
        self._is_running = False
        self._is_paused = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._logger = get_logger()

        # Callbacks
        self._on_result: Optional[Callable[[TranslationResult], None]] = None
        self._on_error: Optional[Callable[[str], None]] = None
        self._on_status_change: Optional[Callable[[str], None]] = None

        # Caching to avoid redundant translations
        self._last_text: str = ""
        self._last_result: Optional[TranslationResult] = None

        # Performance tracking
        self._total_captures = 0
        self._total_translations = 0
        self._consecutive_empty_ocr = 0
        self._last_error: Optional[str] = None

    def set_region(self, region: Region):
        """Set the screen region to capture and translate."""
        self._region = region

    def get_region(self) -> Optional[Region]:
        """Get the current region."""
        return self._region

    def set_callbacks(
        self,
        on_result: Optional[Callable[[TranslationResult], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
        on_status_change: Optional[Callable[[str], None]] = None,
    ):
        """Set callback functions."""
        self._on_result = on_result
        self._on_error = on_error
        self._on_status_change = on_status_change

    def start(self):
        """Start the translation engine."""
        if self._is_running:
            return

        if self._region is None:
            if self._on_error:
                self._on_error("No region selected")
            return

        self._is_running = True
        self._is_paused = False
        self._stop_event.clear()

        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

        if self._on_status_change:
            self._on_status_change("Started")

    def stop(self):
        """Stop the translation engine."""
        if not self._is_running:
            return

        self._is_running = False
        self._stop_event.set()

        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None

        if self._on_status_change:
            self._on_status_change("Stopped")

    def pause(self):
        """Pause the translation engine."""
        self._is_paused = True
        if self._on_status_change:
            self._on_status_change("Paused")

    def resume(self):
        """Resume the translation engine."""
        self._is_paused = False
        if self._on_status_change:
            self._on_status_change("Resumed")

    def is_running(self) -> bool:
        """Check if engine is running."""
        return self._is_running

    def is_paused(self) -> bool:
        """Check if engine is paused."""
        return self._is_paused

    def _run_loop(self):
        """Main translation loop."""
        capture = get_screen_capture()
        ocr = get_ocr_manager()
        translator = get_translation_manager()

        interval_sec = settings.capture_interval_ms / 1000.0
        self._logger.info(f"Translation loop started (interval: {settings.capture_interval_ms}ms)")

        while not self._stop_event.is_set():
            loop_start = time.time()

            if not self._is_paused and self._region:
                try:
                    result = self._process_frame(capture, ocr, translator)
                    if result and self._on_result:
                        self._consecutive_empty_ocr = 0
                        self._on_result(result)
                    elif result is None:
                        # Check for errors from capture/OCR
                        self._handle_empty_result(capture, ocr)
                except Exception as e:
                    self._last_error = f"Processing error: {type(e).__name__}: {e}"
                    self._logger.error(self._last_error)
                    if self._on_error:
                        self._on_error(self._last_error)

            # Wait for next interval
            elapsed = time.time() - loop_start
            sleep_time = max(0, interval_sec - elapsed)
            self._stop_event.wait(sleep_time)

        self._logger.info("Translation loop stopped")

    def _handle_empty_result(self, capture, ocr):
        """Handle empty OCR result and report errors."""
        self._consecutive_empty_ocr += 1

        # Check for capture errors
        capture_error = capture.get_last_error()
        if capture_error:
            self._last_error = capture_error
            if self._on_error:
                self._on_error(f"Capture: {capture_error}")
            return

        # Check for OCR errors
        ocr_error = ocr.get_last_error()
        if ocr_error:
            self._last_error = ocr_error
            # Only report OCR "no text" errors periodically to avoid spam
            if self._consecutive_empty_ocr <= 3 or self._consecutive_empty_ocr % 10 == 0:
                if self._on_error:
                    self._on_error(f"OCR: {ocr_error}")
            return

        # Generic empty result (no specific error)
        if self._consecutive_empty_ocr == 5:
            msg = "No text detected in 5 consecutive captures"
            self._logger.warning(msg)
            if self._on_error:
                self._on_error(msg)

    def _process_frame(
        self,
        capture,
        ocr,
        translator,
    ) -> Optional[TranslationResult]:
        """Process a single frame: capture, OCR, translate."""
        total_start = time.time()

        # Capture screen region
        image = capture.capture_region(self._region)
        if image is None:
            self._logger.translation_debug("Capture returned None")
            return None

        self._total_captures += 1

        # Perform OCR
        ocr_start = time.time()
        text = ocr.recognize(image, settings.source_language)
        ocr_time = (time.time() - ocr_start) * 1000

        # Skip if text is empty or unchanged
        text = text.strip()
        if not text:
            self._logger.translation_debug(f"OCR returned empty text (took {ocr_time:.0f}ms)")
            return None

        if text == self._last_text and self._last_result:
            # Return cached result with updated timing
            self._logger.translation_debug("Using cached translation (text unchanged)")
            return TranslationResult(
                original_text=self._last_result.original_text,
                translated_text=self._last_result.translated_text,
                source_language=self._last_result.source_language,
                target_language=self._last_result.target_language,
                ocr_time_ms=ocr_time,
                translation_time_ms=0,
                total_time_ms=(time.time() - total_start) * 1000,
                timestamp=time.time(),
            )

        # Translate
        trans_start = time.time()
        translated = translator.translate(
            text,
            settings.source_language,
            settings.target_language,
        )
        trans_time = (time.time() - trans_start) * 1000

        self._total_translations += 1

        total_time = (time.time() - total_start) * 1000
        self._logger.translation_debug(
            f"Translation #{self._total_translations}: "
            f"OCR={ocr_time:.0f}ms, Trans={trans_time:.0f}ms, Total={total_time:.0f}ms"
        )

        # Create result
        result = TranslationResult(
            original_text=text,
            translated_text=translated,
            source_language=settings.source_language,
            target_language=settings.target_language,
            ocr_time_ms=ocr_time,
            translation_time_ms=trans_time,
            total_time_ms=total_time,
            timestamp=time.time(),
        )

        # Cache result
        self._last_text = text
        self._last_result = result

        return result

    def translate_once(self) -> Optional[TranslationResult]:
        """Perform a single translation (for testing or manual trigger)."""
        if self._region is None:
            return None

        capture = get_screen_capture()
        ocr = get_ocr_manager()
        translator = get_translation_manager()

        return self._process_frame(capture, ocr, translator)

    def get_stats(self) -> dict:
        """Get engine statistics."""
        return {
            "total_captures": self._total_captures,
            "total_translations": self._total_translations,
            "is_running": self._is_running,
            "is_paused": self._is_paused,
        }


# Singleton instance
_translation_engine: Optional[TranslationEngine] = None


def get_translation_engine() -> TranslationEngine:
    """Get or create the global translation engine."""
    global _translation_engine
    if _translation_engine is None:
        _translation_engine = TranslationEngine()
    return _translation_engine
