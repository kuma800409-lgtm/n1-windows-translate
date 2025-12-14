"""OCR engine abstraction supporting multiple backends."""

import subprocess
import sys
import time
from abc import ABC, abstractmethod
from typing import Optional

from PIL import Image

from n1_translate.config import TESSERACT_LANG_CODES, settings
from n1_translate.utils.logger import get_logger


class OCREngine(ABC):
    """Abstract base class for OCR engines."""

    @abstractmethod
    def recognize(self, image: Image.Image, language: str = "auto") -> str:
        """Perform OCR on an image.

        Args:
            image: PIL Image to process
            language: Language code for OCR

        Returns:
            Recognized text
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the OCR engine is available."""
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Get the name of the OCR engine."""
        pass


class TesseractOCR(OCREngine):
    """Tesseract OCR engine implementation."""

    def __init__(self):
        self._tesseract_path: Optional[str] = None
        self._available: Optional[bool] = None
        self._last_error: Optional[str] = None
        self._logger = get_logger()

    def _get_tesseract_path(self) -> str:
        """Get the Tesseract executable path."""
        if self._tesseract_path is None:
            self._tesseract_path = settings.get_tesseract_path()
            self._logger.ocr_debug(f"Tesseract path resolved to: {self._tesseract_path}")
        return self._tesseract_path

    def is_available(self) -> bool:
        """Check if Tesseract is available."""
        if self._available is not None:
            return self._available

        tesseract_path = self._get_tesseract_path()
        self._logger.ocr_debug(f"Checking Tesseract availability at: {tesseract_path}")

        try:
            import pytesseract

            pytesseract.pytesseract.tesseract_cmd = tesseract_path
            version = pytesseract.get_tesseract_version()
            self._available = True
            self._logger.info(f"Tesseract OCR available (version {version})")
        except Exception as e:
            self._logger.ocr_debug(f"pytesseract check failed: {e}")
            # Try to check if tesseract is in PATH
            try:
                result = subprocess.run(
                    ["tesseract", "--version"],
                    capture_output=True,
                    timeout=5,
                    text=True,
                )
                if result.returncode == 0:
                    self._available = True
                    self._logger.info("Tesseract OCR available via PATH")
                else:
                    self._available = False
                    self._last_error = f"Tesseract returned error: {result.stderr}"
                    self._logger.warning(f"Tesseract not available: {self._last_error}")
            except FileNotFoundError:
                self._available = False
                self._last_error = "Tesseract not found in PATH or configured location"
                self._logger.warning(self._last_error)
            except Exception as e2:
                self._available = False
                self._last_error = f"Tesseract check failed: {e2}"
                self._logger.warning(self._last_error)

        return self._available

    def get_last_error(self) -> Optional[str]:
        """Get the last error message."""
        return self._last_error

    def recognize(self, image: Image.Image, language: str = "auto") -> str:
        """Perform OCR using Tesseract.

        Args:
            image: PIL Image to process
            language: Language code (will be converted to Tesseract format)

        Returns:
            Recognized text (empty string on error)
        """
        self._last_error = None
        start_time = time.time()

        try:
            import pytesseract

            tesseract_path = self._get_tesseract_path()
            pytesseract.pytesseract.tesseract_cmd = tesseract_path

            # Convert language code to Tesseract format
            if language == "auto":
                lang = settings.tesseract_lang
            else:
                lang = TESSERACT_LANG_CODES.get(language, "eng")

            self._logger.ocr_debug(f"Running OCR with lang={lang}, image size={image.size}")

            # Save debug capture if enabled
            logger = get_logger()
            if logger.is_debug_mode():
                save_path = logger.get_capture_save_path()
                if save_path:
                    timestamp = int(time.time() * 1000)
                    capture_file = save_path / f"capture_{timestamp}.png"
                    image.save(capture_file)
                    self._logger.ocr_debug(f"Saved debug capture to: {capture_file}")

            # Perform OCR
            text = pytesseract.image_to_string(
                image,
                lang=lang,
                config="--psm 6",
            )

            elapsed = (time.time() - start_time) * 1000
            text = text.strip()

            if text:
                self._logger.ocr_debug(f"OCR completed in {elapsed:.0f}ms, found {len(text)} chars")
            else:
                self._logger.ocr_debug(f"OCR completed in {elapsed:.0f}ms, no text found")
                self._last_error = "OCR returned empty result (no text detected in image)"

            return text

        except pytesseract.TesseractNotFoundError as e:
            self._last_error = f"Tesseract not found: {e}"
            self._logger.error(self._last_error)
            return ""
        except pytesseract.TesseractError as e:
            self._last_error = f"Tesseract error: {e}"
            self._logger.error(self._last_error)
            return ""
        except Exception as e:
            self._last_error = f"OCR error: {type(e).__name__}: {e}"
            self._logger.error(self._last_error)
            return ""

    def get_name(self) -> str:
        return "Tesseract OCR"


class WindowsOCR(OCREngine):
    """Windows built-in OCR engine (Windows 10/11 only)."""

    def __init__(self):
        self._available: Optional[bool] = None

    def is_available(self) -> bool:
        """Check if Windows OCR is available."""
        if self._available is not None:
            return self._available

        if sys.platform != "win32":
            self._available = False
            return False

        try:
            # Try to import Windows OCR
            import winrt.windows.media.ocr as ocr

            # Check if any OCR language is available
            recognizer_count = len(ocr.OcrEngine.available_recognizer_languages)
            self._available = recognizer_count > 0
        except Exception:
            self._available = False

        return self._available

    def recognize(self, image: Image.Image, language: str = "auto") -> str:
        """Perform OCR using Windows OCR.

        Args:
            image: PIL Image to process
            language: Language code

        Returns:
            Recognized text
        """
        if not self.is_available():
            return ""

        try:
            import asyncio
            import io

            import winrt.windows.graphics.imaging as imaging
            import winrt.windows.media.ocr as ocr
            import winrt.windows.storage.streams as streams

            async def _do_ocr():
                # Convert PIL image to bytes
                img_byte_arr = io.BytesIO()
                image.save(img_byte_arr, format="BMP")
                img_bytes = img_byte_arr.getvalue()

                # Create IRandomAccessStream from bytes
                stream = streams.InMemoryRandomAccessStream()
                writer = streams.DataWriter(stream)
                writer.write_bytes(img_bytes)
                await writer.store_async()
                stream.seek(0)

                # Decode image
                decoder = await imaging.BitmapDecoder.create_async(stream)
                bitmap = await decoder.get_software_bitmap_async()

                # Get OCR engine
                if language == "auto":
                    engine = ocr.OcrEngine.try_create_from_user_profile_languages()
                else:
                    # Try to find matching language
                    for lang in ocr.OcrEngine.available_recognizer_languages:
                        if language in lang.language_tag.lower():
                            engine = ocr.OcrEngine.try_create_from_language(lang)
                            break
                    else:
                        engine = ocr.OcrEngine.try_create_from_user_profile_languages()

                if engine is None:
                    return ""

                # Perform OCR
                result = await engine.recognize_async(bitmap)
                return result.text

            # Run async OCR
            loop = asyncio.new_event_loop()
            try:
                text = loop.run_until_complete(_do_ocr())
            finally:
                loop.close()

            return text.strip()

        except Exception as e:
            print(f"Windows OCR error: {e}")
            return ""

    def get_name(self) -> str:
        return "Windows OCR"


class OCRManager:
    """Manager for OCR engines with fallback support."""

    def __init__(self):
        self._engines: dict[str, OCREngine] = {}
        self._current_engine: Optional[OCREngine] = None
        self._last_error: Optional[str] = None
        self._logger = get_logger()
        self._initialize_engines()

    def _initialize_engines(self):
        """Initialize available OCR engines."""
        self._logger.info("Initializing OCR engines...")

        # Register engines
        self._engines["tesseract"] = TesseractOCR()
        self._engines["windows"] = WindowsOCR()

        # Set current engine based on settings
        preferred = settings.ocr_engine
        self._logger.ocr_debug(f"Preferred OCR engine: {preferred}")

        if preferred in self._engines and self._engines[preferred].is_available():
            self._current_engine = self._engines[preferred]
            self._logger.info(f"Using OCR engine: {self._current_engine.get_name()}")
        else:
            # Fall back to first available engine
            for _name, engine in self._engines.items():
                if engine.is_available():
                    self._current_engine = engine
                    self._logger.info(f"Fallback to OCR engine: {engine.get_name()}")
                    break

        if self._current_engine is None:
            self._last_error = "No OCR engine available. Please install Tesseract OCR."
            self._logger.error(self._last_error)

    def get_available_engines(self) -> list[str]:
        """Get list of available OCR engine names."""
        return [name for name, engine in self._engines.items() if engine.is_available()]

    def set_engine(self, engine_name: str) -> bool:
        """Set the current OCR engine.

        Args:
            engine_name: Name of the engine to use

        Returns:
            True if engine was set successfully
        """
        if engine_name in self._engines and self._engines[engine_name].is_available():
            self._current_engine = self._engines[engine_name]
            self._logger.info(f"Switched to OCR engine: {self._current_engine.get_name()}")
            return True
        self._logger.warning(f"Cannot switch to OCR engine: {engine_name} (not available)")
        return False

    def get_current_engine_name(self) -> Optional[str]:
        """Get the name of the current OCR engine."""
        if self._current_engine:
            return self._current_engine.get_name()
        return None

    def get_last_error(self) -> Optional[str]:
        """Get the last error message from OCR operations."""
        if self._last_error:
            return self._last_error
        if self._current_engine and hasattr(self._current_engine, "get_last_error"):
            return self._current_engine.get_last_error()
        return None

    def recognize(self, image: Image.Image, language: str = "auto") -> str:
        """Perform OCR using the current engine.

        Args:
            image: PIL Image to process
            language: Language code

        Returns:
            Recognized text (empty string if no engine or error)
        """
        self._last_error = None

        if self._current_engine is None:
            self._last_error = "No OCR engine available"
            self._logger.error(self._last_error)
            return ""

        result = self._current_engine.recognize(image, language)

        # Capture any error from the engine
        if hasattr(self._current_engine, "get_last_error"):
            engine_error = self._current_engine.get_last_error()
            if engine_error:
                self._last_error = engine_error

        return result


# Singleton instance
_ocr_manager: Optional[OCRManager] = None


def get_ocr_manager() -> OCRManager:
    """Get or create the global OCR manager instance."""
    global _ocr_manager
    if _ocr_manager is None:
        _ocr_manager = OCRManager()
    return _ocr_manager
