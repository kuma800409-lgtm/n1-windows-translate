"""OCR engine abstraction supporting multiple backends."""

import subprocess
import sys
from abc import ABC, abstractmethod
from typing import Optional

from PIL import Image

from n1_translate.config import TESSERACT_LANG_CODES, settings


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

    def _get_tesseract_path(self) -> str:
        """Get the Tesseract executable path."""
        if self._tesseract_path is None:
            self._tesseract_path = settings.get_tesseract_path()
        return self._tesseract_path

    def is_available(self) -> bool:
        """Check if Tesseract is available."""
        if self._available is not None:
            return self._available

        try:
            import pytesseract

            pytesseract.pytesseract.tesseract_cmd = self._get_tesseract_path()
            pytesseract.get_tesseract_version()
            self._available = True
        except Exception:
            # Try to check if tesseract is in PATH
            try:
                result = subprocess.run(
                    ["tesseract", "--version"],
                    capture_output=True,
                    timeout=5,
                )
                self._available = result.returncode == 0
            except Exception:
                self._available = False

        return self._available

    def recognize(self, image: Image.Image, language: str = "auto") -> str:
        """Perform OCR using Tesseract.

        Args:
            image: PIL Image to process
            language: Language code (will be converted to Tesseract format)

        Returns:
            Recognized text
        """
        try:
            import pytesseract

            pytesseract.pytesseract.tesseract_cmd = self._get_tesseract_path()

            # Convert language code to Tesseract format
            if language == "auto":
                # Use multiple languages for auto-detection
                lang = settings.tesseract_lang
            else:
                lang = TESSERACT_LANG_CODES.get(language, "eng")

            # Perform OCR
            text = pytesseract.image_to_string(
                image,
                lang=lang,
                config="--psm 6",  # Assume uniform block of text
            )

            return text.strip()

        except Exception as e:
            print(f"Tesseract OCR error: {e}")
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
        self._initialize_engines()

    def _initialize_engines(self):
        """Initialize available OCR engines."""
        # Register engines
        self._engines["tesseract"] = TesseractOCR()
        self._engines["windows"] = WindowsOCR()

        # Set current engine based on settings
        preferred = settings.ocr_engine
        if preferred in self._engines and self._engines[preferred].is_available():
            self._current_engine = self._engines[preferred]
        else:
            # Fall back to first available engine
            for engine in self._engines.values():
                if engine.is_available():
                    self._current_engine = engine
                    break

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
            return True
        return False

    def get_current_engine_name(self) -> Optional[str]:
        """Get the name of the current OCR engine."""
        if self._current_engine:
            return self._current_engine.get_name()
        return None

    def recognize(self, image: Image.Image, language: str = "auto") -> str:
        """Perform OCR using the current engine.

        Args:
            image: PIL Image to process
            language: Language code

        Returns:
            Recognized text
        """
        if self._current_engine is None:
            print("No OCR engine available")
            return ""

        return self._current_engine.recognize(image, language)


# Singleton instance
_ocr_manager: Optional[OCRManager] = None


def get_ocr_manager() -> OCRManager:
    """Get or create the global OCR manager instance."""
    global _ocr_manager
    if _ocr_manager is None:
        _ocr_manager = OCRManager()
    return _ocr_manager
